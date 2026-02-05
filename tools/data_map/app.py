"""Data map service (FastAPI)."""

import json
import os
from pathlib import Path
from typing import Mapping

from fastapi import FastAPI

DEFAULT_PATH = Path(__file__).resolve().parent / 'data_map.json'

app = FastAPI(title='di-effect data map')


def _load_snapshot() -> Mapping[str, object]:
    path = Path(os.getenv('DI_EFFECT_DATA_MAP_PATH') or DEFAULT_PATH)
    if not path.exists():
        return {'snapshot_time': None, 'datasets': [], 'lineage': []}
    return json.loads(path.read_text(encoding='utf-8'))


@app.get('/data-map')
def get_data_map() -> Mapping[str, object]:
    return _load_snapshot()
