"""Generate data map health override payloads.

Env vars:
- DI_EFFECT_DATA_MAP_HEALTH_DATASETS: comma list of dataset ids.
- DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE: JSON file path for template or mapping.
- DI_EFFECT_DATA_MAP_HEALTH_OUT: output path for overrides JSON.
"""

# ============================================================================
# Imports
# ============================================================================

import copy
import json
import os
import sys
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Tuple

from examples.data_platform._shared._health_snapshot_utils import DEFAULT_HOT_PATH_HEALTH

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_pythonpath() -> None:
    """Internal helper for bootstrap pythonpath."""
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    packages_dir = REPO_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if src.is_dir():
                sys.path.insert(0, str(src))


def _env(name: str, default: str = '') -> str:
    """Internal helper for env."""
    value = os.getenv(name)
    if value:
        return value
    return default


def _parse_dataset_ids(raw: str) -> Tuple[str, ...]:
    """Parse dataset IDs."""
    if not raw:
        return ('ds://market/minute_rt',)
    cleaned = raw.replace(';', ',').replace('\n', ',')
    items = []
    for chunk in cleaned.split(','):
        for token in chunk.split():
            item = token.strip()
            if item:
                items.append(item)
    seen = set()
    ordered = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return tuple(ordered)


def _load_template(path: Path) -> Mapping[str, object]:
    """Load template."""
    if not path.exists():
        return {}
    payload = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(payload, Mapping):
        return {}
    return payload


def _resolve_output_path() -> Path:
    """Resolve output path."""
    raw = _env('DI_EFFECT_DATA_MAP_HEALTH_OUT')
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path
    return REPO_ROOT / 'var' / 'tools' / 'data_map' / 'health_overrides.json'


def build_health_overrides() -> Dict[str, Mapping[str, object]]:
    dataset_ids = _parse_dataset_ids(_env('DI_EFFECT_DATA_MAP_HEALTH_DATASETS'))
    template = copy.deepcopy(DEFAULT_HOT_PATH_HEALTH)
    overrides: Dict[str, Mapping[str, object]] = {}
    template_path_raw = _env('DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE')
    if template_path_raw:
        template_path = Path(template_path_raw)
        if not template_path.is_absolute():
            template_path = REPO_ROOT / template_path
        payload = _load_template(template_path)
        if payload and all(isinstance(value, Mapping) for value in payload.values()):
            for dataset_id, value in payload.items():
                if isinstance(value, Mapping):
                    overrides[str(dataset_id)] = dict(value)
        elif payload:
            template.update(payload)
    for dataset_id in dataset_ids:
        overrides.setdefault(dataset_id, copy.deepcopy(template))
    return overrides


def main() -> int:
    payload = build_health_overrides()
    output_path = _resolve_output_path()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return 0


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())

# ============================================================================
# Module State
# ============================================================================

_BOOTSTRAP = _bootstrap_pythonpath()
