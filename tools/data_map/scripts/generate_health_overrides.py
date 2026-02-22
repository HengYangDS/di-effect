"""Generate data map health override payloads.

Env vars:
- DI_EFFECT_DATA_MAP_HEALTH_DATASETS: comma list of dataset ids.
- DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE: JSON file path for template or mapping.
- DI_EFFECT_DATA_MAP_HEALTH_OUT: output path for overrides JSON.
"""

# ============================================================================
# Imports
# ============================================================================

import copy  # noqa: I001 - keep section spacing aligned with module layout rules
import json
import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Tuple

# ============================================================================
# Local Imports
# ============================================================================

from scripts._shared._bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = Path(__file__).resolve().parents[3]

# ============================================================================
# Helpers
# ============================================================================


def _env(name: str, default: str = '') -> str:
    """Read env."""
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


def _build_health_overrides(
    template_defaults: Mapping[str, object],
) -> Dict[str, Mapping[str, object]]:
    dataset_ids = _parse_dataset_ids(_env('DI_EFFECT_DATA_MAP_HEALTH_DATASETS'))
    template = copy.deepcopy(template_defaults)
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    bootstrap_repo_paths(Path(__file__))
    from examples.solutions.data_platform._shared._health_snapshot_utils import (
        DEFAULT_HOT_PATH_HEALTH,
    )

    payload = _build_health_overrides(DEFAULT_HOT_PATH_HEALTH)
    output_path = _resolve_output_path()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
