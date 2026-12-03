"""
trend_rag_sdk.registry
=============================================================================
Single Source of Truth (SSOT) Version & Project Root Governance.
All Trend Intelligence modules and MCP tools MUST query version metadata
dynamically via this module. Hardcoding version strings in code, reports,
or MCP responses is prohibited.
"""

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List


def get_project_root() -> Path:
    """Returns the canonical root directory of AI FactCheck Hub."""
    return Path(__file__).resolve().parent.parent


def get_registry_path() -> Path:
    """Returns the path to trend_registry.json (SSOT)."""
    return get_project_root() / "trend_registry.json"


def load_registry() -> Dict[str, Any]:
    """Loads trend_registry.json dynamically from disk (no stale cache)."""
    reg_path = get_registry_path()
    if not reg_path.exists():
        return {
            "active_version": "0.0.0-uninitialized",
            "active_champion": "0.0.0-uninitialized",
            "active_codename": "uninitialized",
            "versions": [],
        }
    return json.loads(reg_path.read_text(encoding="utf-8"))


def get_active_version() -> str:
    """Returns the active SemVer string from trend_registry.json."""
    reg = load_registry()
    return str(reg.get("active_version") or reg.get("active_champion") or "0.0.0-unknown")


def get_active_semver() -> str:
    """Converts SSOT active version to canonical PEP 440 3-part SemVer."""
    raw = get_active_version().lstrip("vV")
    parts = raw.split(".")
    while len(parts) < 3:
        parts.append("0")
    return ".".join(parts[:3])


def get_active_champion() -> str:
    """Returns the active champion version identifier from trend_registry.json."""
    return str(load_registry().get("active_champion", "unknown"))


def get_active_codename() -> str:
    """Returns the active champion codename from trend_registry.json."""
    reg = load_registry()
    return str(reg.get("active_codename") or reg.get("active_champion") or "unknown")


def get_manifest_hash() -> str:
    """Returns short SHA-256 hash of trend_registry.json for Runtime Self-Reporting."""
    reg_path = get_registry_path()
    if not reg_path.exists():
        return "missing"
    return hashlib.sha256(reg_path.read_bytes()).hexdigest()[:12]


def get_git_sha() -> str:
    """Returns short HEAD git SHA for Runtime Self-Reporting (best-effort, <20ms)."""
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(get_project_root()),
            stderr=subprocess.DEVNULL,
            timeout=2,
        )
        return out.decode("utf-8", errors="replace").strip()
    except Exception:
        return "unknown"


def sync_version_manifests() -> Dict[str, Any]:
    """
    Synchronizes pyproject.toml strictly from trend_registry.json (SSOT).
    Guarantees zero VG-03 manifest drift across the repository.
    """
    ver = get_active_version()
    semver = get_active_semver()
    updated: List[str] = []

    pyproject = get_project_root() / "pyproject.toml"
    if pyproject.exists():
        txt = pyproject.read_text(encoding="utf-8")
        new_txt = re.sub(r'(?m)^version\s*=\s*"[^"]+"', f'version = "{semver}"', txt, count=1)
        if new_txt != txt:
            pyproject.write_text(new_txt, encoding="utf-8")
            updated.append(str(pyproject))

    return {
        "success": True,
        "active_version": ver,
        "semver": semver,
        "manifest_hash": get_manifest_hash(),
        "updated_files": updated,
    }


def get_registry_summary(include_vault_stats: bool = True) -> Dict[str, Any]:
    """Returns a Token-Diet Runtime Self-Reporting summary of Trend Intelligence."""
    reg = load_registry()
    summary: Dict[str, Any] = {
        "project": reg.get("project_name", "Trend Intelligence"),
        "active_version": reg.get("active_version"),
        "active_champion": reg.get("active_champion"),
        "active_codename": reg.get("active_codename"),
        "git_sha": get_git_sha(),
        "manifest_hash": get_manifest_hash(),
        "module_count": len(reg.get("active_modules", {})),
        "version_history_count": len(reg.get("versions", [])),
        "project_root": str(get_project_root()),
        "registry_path": str(get_registry_path()),
    }
    if include_vault_stats:
        try:
            from tools.local_vault import get_vault_stats, get_vault_path
            vp = get_vault_path()
            if vp.exists():
                summary["local_vault"] = get_vault_stats(vp)
            else:
                summary["local_vault"] = {"exists": False, "vault_path": str(vp)}
        except Exception as e:
            summary["local_vault"] = {"error": str(e)}
    return summary
