"""
Configuration loader.
Reads config.yaml from ~/.pto/config.yaml or ./config.yaml (project root).
"""

import logging
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

_SEARCH_PATHS = [
    Path.home() / ".pto" / "config.yaml",
    Path(__file__).parent.parent / "config.yaml",
]

_config_cache: dict | None = None


def load_config(path: Path | None = None) -> dict:
    """Return the merged configuration dict (cached after first load)."""
    global _config_cache
    if _config_cache is not None and path is None:
        return _config_cache

    if path is not None:
        candidates = [path]
    else:
        candidates = _SEARCH_PATHS

    for candidate in candidates:
        if candidate.exists():
            with candidate.open() as f:
                cfg = yaml.safe_load(f) or {}
            logger.info("Loaded config from %s", candidate)
            if path is None:
                _config_cache = cfg
            return cfg

    logger.warning(
        "No config.yaml found in %s; using empty config.",
        [str(p) for p in candidates],
    )
    return {}


def get(key: str, default=None):
    """Dot-notation accessor, e.g. get('jira.base_url')."""
    cfg = load_config()
    parts = key.split(".")
    node = cfg
    for part in parts:
        if not isinstance(node, dict):
            return default
        node = node.get(part)
        if node is None:
            return default
    return node
