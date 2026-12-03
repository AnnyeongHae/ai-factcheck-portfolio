#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tools/ensure_fresh_harvest.py
==============================================================================
P1 Self-Healing Harvest Guard for 11:00 / 23:00 KST Regular Settlement Crons.
Detects when GitHub Actions `on: schedule` silently drops runs (unclassified==0
and latest created_at >= max_stale_hours) and automatically runs a fallback
harvest + H-V-D spike recomputation so settlement never ends with 0 items.
==============================================================================
"""

import argparse
import os
import subprocess
import sys
from datetime import datetime, timezone
from typing import Dict, Any

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)
TOOLS_DIR = os.path.join(ROOT_DIR, "tools")
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

from db_config import get_db_connection


def check_harvest_freshness() -> Dict[str, Any]:
    """Query DB for unclassified count and hours elapsed since latest harvest."""
    conn = get_db_connection()
    if not conn:
        return {"ok": False, "error": "DB connection failed"}
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT
                COUNT(*) FILTER (WHERE is_classified = FALSE OR raw_payload->'ai_enrichment' IS NULL) AS unclassified,
                MAX(created_at) AS latest_created_at,
                COUNT(*) AS total_items
            FROM raw_trends_inbox;
            """
        )
        unclassified, latest_created_at, total_items = cur.fetchone()
        cur.close()
    finally:
        conn.close()

    now_utc = datetime.now(timezone.utc)
    if latest_created_at is not None:
        if latest_created_at.tzinfo is None:
            latest_created_at = latest_created_at.replace(tzinfo=timezone.utc)
        hours_since = round((now_utc - latest_created_at).total_seconds() / 3600.0, 2)
    else:
        hours_since = 999.0

    return {
        "ok": True,
        "unclassified": int(unclassified or 0),
        "total_items": int(total_items or 0),
        "latest_created_at": latest_created_at.isoformat() if latest_created_at else None,
        "hours_since_last_harvest": hours_since,
    }


def ensure_fresh_harvest(
    max_stale_hours: float = 6.0,
    mode: str = "local",
    force: bool = False,
) -> Dict[str, Any]:
    """
    If unclassified == 0 and hours_since_last_harvest >= max_stale_hours (or force=True),
    automatically triggers a fallback harvest to heal GitHub Actions schedule drops.
    """
    status = check_harvest_freshness()
    if not status.get("ok"):
        return status

    needs_heal = force or (
        status["unclassified"] == 0 and status["hours_since_last_harvest"] >= max_stale_hours
    )
    status["needs_heal"] = needs_heal
    status["healed"] = False

    if not needs_heal:
        print(
            f"[Self-Healing] Harvest fresh (unclassified={status['unclassified']}, "
            f"last={status['hours_since_last_harvest']}h ago < {max_stale_hours}h). No fallback needed.",
            flush=True,
        )
        return status

    print(
        f"[Self-Healing] Stale harvest detected! unclassified={status['unclassified']}, "
        f"last={status['hours_since_last_harvest']}h ago (>= {max_stale_hours}h). "
        f"Running fallback mode='{mode}'...",
        flush=True,
    )

    if mode == "check":
        return status

    if mode == "github":
        res = subprocess.run(
            ["gh", "workflow", "run", "deploy_pages.yml"],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
        )
        status["healed"] = res.returncode == 0
        status["dispatch_output"] = (res.stdout or res.stderr).strip()
        return status

    # Default: local residential-IP fallback (bypasses GitHub Actions cron drops & Azure IP Reddit 429s)
    py_exe = sys.executable
    harvest_cmd = [py_exe, "-u", os.path.join(TOOLS_DIR, "harvest_trends.py")]
    spike_cmd = [py_exe, "-u", os.path.join(TOOLS_DIR, "recompute_spike_scores.py"), "--commit"]

    h_res = subprocess.run(harvest_cmd, cwd=ROOT_DIR)
    if h_res.returncode != 0:
        status["error"] = f"harvest_trends.py exited with code {h_res.returncode}"
        return status

    s_res = subprocess.run(spike_cmd, cwd=ROOT_DIR)
    if s_res.returncode != 0:
        status["error"] = f"recompute_spike_scores.py exited with code {s_res.returncode}"
        return status

    after = check_harvest_freshness()
    status["healed"] = True
    status["after"] = after
    print(
        f"[Self-Healing] Fallback harvest complete! New unclassified={after.get('unclassified')}, "
        f"total={after.get('total_items')}.",
        flush=True,
    )
    return status


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Self-Healing Harvest Freshness Guard")
    parser.add_argument("--max-stale-hours", type=float, default=6.0)
    parser.add_argument("--mode", choices=["local", "github", "check"], default="local")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    result = ensure_fresh_harvest(
        max_stale_hours=args.max_stale_hours,
        mode=args.mode,
        force=args.force,
    )
    if args.mode == "check" and result.get("needs_heal"):
        sys.exit(2)
    if not result.get("ok") or result.get("error"):
        sys.exit(1)
