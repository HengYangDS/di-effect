"""Data-map snapshot generation runtime.

Responsibility: materialize the demo data-map snapshot used by the local data-map service.
Usage: call ``main()`` from the package-owned `di-effect tools data-map` command runtime.
Boundary: generation logic only; public CLI binding lives in the data-map runtime command module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from di_effect_core.runtime.clock.protocol import Clock
from di_effect_core.runtime.clock.system import system_clock
from di_effect_stdlib.config.env import get_env

# isort: split
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping
from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_repo_paths

# ============================================================================
# Type Checking
# ============================================================================

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Bootstrap
# ============================================================================

_REPO_ROOT = bootstrap_repo_paths()

# ============================================================================
# Private Helpers
# ============================================================================


def _load_health_overrides() -> Mapping[str, Mapping[str, object]]:
    raw = str(get_env('DI_EFFECT_DATA_MAP_HEALTH_PATH', default='') or '').strip()
    if not raw:
        return {}
    path = Path(raw)
    if not path.is_absolute():
        path = _REPO_ROOT / path
    if not path.exists():
        return {}
    payload = load_toml_mapping(path) if path.suffix == '.toml' else load_json_mapping(path)
    overrides: dict[str, dict[str, object]] = {}
    for dataset_id, fields in payload.items():
        if isinstance(fields, Mapping):
            overrides[str(dataset_id)] = {str(key): value for key, value in fields.items()}
    return overrides


def _apply_health_overrides(
    snapshot: dict[str, object],
    overrides: Mapping[str, Mapping[str, object]],
) -> None:
    datasets = snapshot.get('datasets')
    if not isinstance(datasets, list):
        return
    for dataset in datasets:
        dataset_payload = _mutable_string_mapping(dataset)
        if dataset_payload is None:
            continue
        dataset_id = dataset_payload.get('id')
        if not dataset_id:
            continue
        health = overrides.get(str(dataset_id))
        if health:
            for key, value in health.items():
                dataset_payload[str(key)] = value


def _mutable_string_mapping(value: object) -> dict[str, object] | None:
    if not isinstance(value, dict):
        return None
    return cast('dict[str, object]', value)


def _build_spec() -> 'PipelineSpec':
    from di_effect_data.pipeline.dsl.steps import pipeline
    from di_effect_data.pipeline.spec.core import StepSpec

    def _extract_raw() -> int:
        return 1

    def _compute_factor(value: int) -> int:
        return value + 1

    extract_raw = StepSpec(name='_extract_raw', fn=_extract_raw, outputs=('raw_bars',))
    compute_factor = StepSpec(
        name='_compute_factor',
        fn=_compute_factor,
        inputs=('raw_bars',),
        outputs=('factor_daily',),
    )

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
        .steps(extract_raw, compute_factor)
        .build()
    )


# ============================================================================
# Main
# ============================================================================


def main(*, clock: Clock | None = None) -> int:
    """Materialize the demo data-map snapshot."""
    from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot

    spec = _build_spec()
    active_clock = system_clock() if clock is None else clock
    snapshot = build_data_map_snapshot((spec,), snapshot_time=active_clock.utc_now().isoformat())
    health_overrides = _load_health_overrides()
    if health_overrides:
        _apply_health_overrides(snapshot, health_overrides)
    base = str(get_env('DI_EFFECT_DATA_MAP_OUT_DIR', default='') or '').strip()
    if base:
        out_dir = Path(base)
        if not out_dir.is_absolute():
            out_dir = _REPO_ROOT / out_dir
    else:
        out_dir = _REPO_ROOT / 'var' / 'tools' / 'data_map'
    path = out_dir / 'data_map.json'
    write_json_mapping(path, snapshot, ensure_parent=True)
    return 0
