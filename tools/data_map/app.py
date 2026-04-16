"""Data map service (FastAPI)."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping

try:
    from fastapi import FastAPI
except ImportError:  # pragma: no cover - exercised on py36 compatibility lanes
    FastAPI = None

# ============================================================================
# Local Imports
# ============================================================================

# isort: split
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))
DEFAULT_PATH = REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'

app = FastAPI(title='di-effect data map') if FastAPI is not None else None

# ============================================================================
# Helpers
# ============================================================================


def _load_snapshot() -> Mapping[str, object]:
    """Load snapshot."""
    path = Path(get_env('DI_EFFECT_DATA_MAP_PATH', default=None) or DEFAULT_PATH)
    if not path.exists():
        return {'snapshot_time': None, 'datasets': [], 'lineage': []}
    return load_json_mapping(path)


def _get_data_map() -> Mapping[str, object]:
    """Get data map."""
    return _load_snapshot()


if app is not None:
    app.get('/data-map')(_get_data_map)
