"""Data map service (FastAPI)."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from typing import Any
from typing import Mapping

# isort: split
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()
_DEFAULT_PATH = _REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'
app: Any = importlib.import_module('fastapi').FastAPI(title='di-effect data map')

# ============================================================================
# Private Helpers
# ============================================================================


def _load_snapshot() -> Mapping[str, object]:
    configured_path = get_env('DI_EFFECT_DATA_MAP_PATH', default=None)
    path = Path(str(configured_path)) if configured_path else _DEFAULT_PATH
    if not path.exists():
        return {'snapshot_time': None, 'datasets': [], 'lineage': []}
    return load_json_mapping(path)


def _get_data_map() -> Mapping[str, object]:
    return _load_snapshot()


if app is not None:
    app.get('/data-map')(_get_data_map)
