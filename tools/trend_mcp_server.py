#!/usr/bin/env python3
"""
Trend & Tech Intelligence FastMCP Server — Backward-Compatible Entrypoint Shim.
Canonical SSOT implementation lives in `trend_rag_sdk/mcp_server.py`.
Preserves 100% compatibility with existing `mcp_config.json` and Agent Harness Federation (`tools.trend_mcp_server`).
"""

import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from trend_rag_sdk.mcp_server import (
    mcp,
    get_client,
    trend_version_info,
    search_tech_trends,
    compare_tech_ab_test,
    get_tech_deep_dive,
    get_daily_viral_spikes,
    query_verified_factchecks,
    conduct_4pillar_factcheck,
)

__all__ = [
    "mcp",
    "get_client",
    "trend_version_info",
    "search_tech_trends",
    "compare_tech_ab_test",
    "get_tech_deep_dive",
    "get_daily_viral_spikes",
    "query_verified_factchecks",
    "conduct_4pillar_factcheck",
]

if __name__ == "__main__":
    mcp.run()
