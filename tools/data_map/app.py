"""Data map service (FastAPI)."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Mapping
from typing import Optional

from fastapi import FastAPI

try:
    from di_effect_stdlib.config.env import get_env as _get_env
except ImportError:  # pragma: no cover - optional package
    _get_env = None

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'

app = FastAPI(title='di-effect data map')

# ============================================================================
# Helpers
# ============================================================================


def _read_env(name: str) -> Optional[str]:
    """Read environment value with optional stdlib support."""
    if _get_env is None:
        return os.getenv(name)
    return _get_env(name, default=None)


def _load_snapshot() -> Mapping[str, object]:
    """Load snapshot."""
    path = Path(_read_env('DI_EFFECT_DATA_MAP_PATH') or DEFAULT_PATH)
    if not path.exists():
        return {'snapshot_time': None, 'datasets': [], 'lineage': []}
    return json.loads(path.read_text(encoding='utf-8'))


@app.get('/data-map')
def _get_data_map() -> Mapping[str, object]:
    return _load_snapshot()
