"""Data-map health override generation runtime.

Responsibility: materialize optional data-map health override payloads for local demos.
Usage: call ``main()`` from the package-owned `di-effect tools data-map` command runtime.
Boundary: generation logic only; public CLI binding lives in the data-map runtime command module.
"""

# ============================================================================
# Imports
# ============================================================================

import copy
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Tuple

# isort: split
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import optional_text

# ============================================================================
# Types and Constants
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Public API
# ============================================================================


def main() -> int:
    """Materialize data-map health override payloads."""
    from examples.solutions.data_platform._shared._data_map_health import DEFAULT_HOT_PATH_HEALTH

    payload = _build_health_overrides(DEFAULT_HOT_PATH_HEALTH)
    output_path = _resolve_output_path()
    write_json_mapping(output_path, payload, ensure_parent=True)
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_dataset_ids(raw: str) -> Tuple[str, ...]:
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


def _load_template(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}
    return mapping_or_empty(load_json_mapping(path))


def _resolve_output_path() -> Path:
    raw = optional_text(get_env('DI_EFFECT_DATA_MAP_HEALTH_OUT', default=''))
    if raw is not None:
        path = Path(raw)
        if not path.is_absolute():
            path = _REPO_ROOT / path
        return path
    return _REPO_ROOT / 'var' / 'tools' / 'data_map' / 'health_overrides.json'


def _build_health_overrides(
    template_defaults: Mapping[str, object],
) -> Dict[str, Mapping[str, object]]:
    dataset_ids = _parse_dataset_ids(
        optional_text(get_env('DI_EFFECT_DATA_MAP_HEALTH_DATASETS', default='')) or ''
    )
    template: Dict[str, object] = dict(copy.deepcopy(template_defaults))
    overrides: Dict[str, Mapping[str, object]] = {}
    template_path_raw = optional_text(get_env('DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE', default=''))
    if template_path_raw is not None:
        template_path = Path(template_path_raw)
        if not template_path.is_absolute():
            template_path = _REPO_ROOT / template_path
        payload = _load_template(template_path)
        if payload and all(isinstance(value, Mapping) for value in payload.values()):
            for dataset_id, value in payload.items():
                if isinstance(value, Mapping):
                    overrides[str(dataset_id)] = mapping_or_empty(value)
        elif payload:
            template.update(payload)
    for dataset_id in dataset_ids:
        overrides.setdefault(dataset_id, copy.deepcopy(template))
    return overrides
