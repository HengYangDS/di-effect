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
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Tuple

# ============================================================================
# Local Imports
# ============================================================================

# isort: split
from di_effect_stdlib.config.env import get_env
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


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
<<<<<<< HEAD
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
||||||| cdf0a5b61
    payload = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(payload, Mapping):
=======
    payload = load_json_mapping(path)
    if not isinstance(payload, Mapping):
>>>>>>> dev
        return {}
    return payload


def _resolve_output_path() -> Path:
    """Resolve output path."""
    raw = get_env('DI_EFFECT_DATA_MAP_HEALTH_OUT', default='')
    if raw:
        path = Path(raw)
        if not path.is_absolute():
            path = REPO_ROOT / path
        return path
    return REPO_ROOT / 'var' / 'tools' / 'data_map' / 'health_overrides.json'


def _build_health_overrides(
    template_defaults: Mapping[str, object],
) -> Dict[str, Mapping[str, object]]:
    """Build health overrides."""
    dataset_ids = _parse_dataset_ids(get_env('DI_EFFECT_DATA_MAP_HEALTH_DATASETS', default=''))
    template = copy.deepcopy(template_defaults)
    overrides: Dict[str, Mapping[str, object]] = {}
    template_path_raw = get_env('DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE', default='')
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
    """CLI entrypoint."""
    from examples.solutions.data_platform._shared._data_map_health import DEFAULT_HOT_PATH_HEALTH

    payload = _build_health_overrides(DEFAULT_HOT_PATH_HEALTH)
    output_path = _resolve_output_path()
    write_json_mapping(output_path, payload, ensure_parent=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
