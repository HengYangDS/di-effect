"""Data map service (FastAPI)."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from pathlib import Path
from typing import Mapping

from fastapi import FastAPI

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = REPO_ROOT / 'var' / 'tools' / 'data_map' / 'data_map.json'

app = FastAPI(title='di-effect data map')

# ============================================================================
# Helpers
# ============================================================================


def _load_snapshot() -> Mapping[str, object]:
    """Load snapshot."""
    path = Path(os.getenv('DI_EFFECT_DATA_MAP_PATH') or DEFAULT_PATH)
    if not path.exists():
        return {'snapshot_time': None, 'datasets': [], 'lineage': []}
    return json.loads(path.read_text(encoding='utf-8'))


@app.get('/data-map')
def _get_data_map() -> Mapping[str, object]:
    return _load_snapshot()
