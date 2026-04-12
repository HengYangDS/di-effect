"""Generate a data map snapshot for the demo service.

Optional:
- DI_EFFECT_DATA_MAP_HEALTH_PATH points to a JSON map of dataset health fields.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Mapping

from di_effect_stdlib.config.env import get_env

# ============================================================================
# Local Imports
# ============================================================================
from di_effect_stdlib.config.loaders.files import load_json_mapping
<<<<<<< HEAD
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.config.loaders.files import write_json_document
||||||| cdf0a5b61

from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from di_effect_stdlib.config.env import get_env
=======
from di_effect_stdlib.config.loaders.files import load_toml_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
>>>>>>> dev
from di_effect_tooling.repo.bootstrap import bootstrap_repo_paths

# ============================================================================
# Config
# ============================================================================

REPO_ROOT = bootstrap_repo_paths(Path(__file__))

# ============================================================================
# Helpers
# ============================================================================


def _load_health_overrides() -> Mapping[str, Mapping[str, object]]:
    """Load health overrides."""
    raw = get_env('DI_EFFECT_DATA_MAP_HEALTH_PATH', default=None)
    if not raw:
        return {}
    path = Path(raw)
    if not path.is_absolute():
        path = REPO_ROOT / path
    if not path.exists():
        return {}
    if path.suffix in ('.toml', '.tml'):
        payload = load_toml_mapping(path)
    else:
        payload = load_json_mapping(path)
    if not isinstance(payload, Mapping):
        return {}
    return {
        str(dataset_id): fields
        for dataset_id, fields in payload.items()
        if isinstance(fields, Mapping)
    }


def _apply_health_overrides(
    snapshot: Mapping[str, object],
    overrides: Mapping[str, Mapping[str, object]],
) -> None:
    """Apply health overrides."""
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, list):
        return
    for dataset in datasets:
        if not isinstance(dataset, dict):
            continue
        dataset_id = dataset.get('id')
        if not dataset_id:
            continue
        health = overrides.get(str(dataset_id))
        if health:
            dataset.update(health)


def _build_spec():
    """Build spec."""
    from di_effect_data.pipeline.steps import pipeline
    from di_effect_data.pipeline.steps import step

    @step(outputs=('raw_bars',))
    def _extract_raw() -> int:
        return 1

    @step(inputs=('raw_bars',), outputs=('factor_daily',))
    def _compute_factor(value: int) -> int:
        return value + 1

    return (
        pipeline(
            'a_share_data_map',
            metadata={
                'catalog.owner': 'quant-platform',
                'catalog.tier': 'gold',
                'governance.classification': 'internal',
                'release.version': 'v1',
            },
        )
        .steps(_extract_raw, _compute_factor)
        .build()
    )


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    from di_effect_data.data_map import build_data_map_snapshot

    spec = _build_spec()
    snapshot_time = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    snapshot = build_data_map_snapshot(spec, snapshot_time=snapshot_time)
    health_overrides = _load_health_overrides()
    if health_overrides:
        _apply_health_overrides(snapshot, health_overrides)
    base = get_env('DI_EFFECT_DATA_MAP_OUT_DIR', default=None)
    if base:
        out_dir = Path(base)
        if not out_dir.is_absolute():
            out_dir = REPO_ROOT / out_dir
    else:
        out_dir = REPO_ROOT / 'var' / 'tools' / 'data_map'
    path = out_dir / 'data_map.json'
<<<<<<< HEAD
    write_json_document(path, snapshot)
||||||| cdf0a5b61
    path.write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
=======
    write_json_mapping(path, snapshot, ensure_parent=True)
>>>>>>> dev
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
