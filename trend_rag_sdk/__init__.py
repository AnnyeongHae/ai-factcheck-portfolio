"""
Trend RAG SDK
Python client for 28,500+ Tech Trends and Factchecks Database.
"""

from .client import TrendRAGClient, TrendItem
from .factcheck import FactcheckEngine, FourPillarEvidenceHarvester, estimate_tokens
from .registry import (
    get_active_version,
    get_active_semver,
    get_active_champion,
    get_active_codename,
    get_manifest_hash,
    get_git_sha,
    get_registry_summary,
    load_registry,
    sync_version_manifests,
)

__version__ = get_active_version()
__all__ = [
    "TrendRAGClient",
    "TrendItem",
    "FactcheckEngine",
    "FourPillarEvidenceHarvester",
    "estimate_tokens",
    "get_active_version",
    "get_active_semver",
    "get_active_champion",
    "get_active_codename",
    "get_manifest_hash",
    "get_git_sha",
    "get_registry_summary",
    "load_registry",
    "sync_version_manifests",
    "__version__",
]
