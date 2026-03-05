"""Validate example pipeline specs under strict policy rules."""

# ============================================================================
# Imports
# ============================================================================

import sys
import tempfile
from contextlib import suppress
from pathlib import Path
from typing import TYPE_CHECKING
from typing import Iterable
from typing import Tuple

if TYPE_CHECKING:
    from di_effect_data.pipeline.spec.core import PipelineSpec

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = Path(__file__).resolve().parents[2]

# ============================================================================
# Helpers
# ============================================================================


def _collect_specs(base_dir: Path) -> Tuple[Tuple[str, 'PipelineSpec'], ...]:
    """Return collect specs."""
    from examples.advanced_production.feature_store import build_stage5_feature_store_spec
    from examples.advanced_production.governance import build_stage2_governance_spec
    from examples.advanced_production.monitoring import build_stage1_monitoring_spec
    from examples.advanced_production.streaming import build_stage3_streaming_spec
    from examples.cdc_and_pit.binlog_realtime import build_binlog_cdc_poc
    from examples.cdc_and_pit.cdc_to_pit import build_cdc_pit_poc
    from examples.data_fusion.multi_sink import build_multi_sink_poc
    from examples.data_fusion.multi_source_fusion import build_multi_source_poc
    from examples.data_fusion.multi_source_pit import build_multi_source_pit_poc
    from examples.data_ingestion.hybrid_storage import build_db_to_object_store_poc
    from examples.data_ingestion.hybrid_storage import build_object_store_to_db_poc
    from examples.data_ingestion.rdbms_connector import build_rdbms_poc
    from examples.dsl_and_pipelines.pipeline import build_spec
    from examples.quant_scenarios._daily_factor_pipeline.airflow import (
        _build_quant_daily_airflow_pipeline,
    )

    db_path = base_dir / 'orders.db'
    csv_path = base_dir / 'orders.csv'
    return (
        ('multi_sink_poc', build_multi_sink_poc(base_dir)),
        ('object_store_to_db_poc', build_object_store_to_db_poc(base_dir)),
        ('db_to_object_store_poc', build_db_to_object_store_poc(base_dir)),
        ('rdbms_poc', build_rdbms_poc(base_dir)),
        ('multi_source_fusion_poc', build_multi_source_poc(base_dir, db_path, csv_path)),
        ('multi_source_pit_poc', build_multi_source_pit_poc(base_dir)),
        ('cdc_pit_poc', build_cdc_pit_poc(base_dir)),
        ('binlog_cdc_pit_poc', build_binlog_cdc_poc(base_dir)),
        ('quant_daily_airflow_pipeline', _build_quant_daily_airflow_pipeline()),
        ('stage1_monitoring_spec', build_stage1_monitoring_spec()),
        ('stage2_governance_spec', build_stage2_governance_spec()),
        ('stage3_streaming_spec', build_stage3_streaming_spec()),
        ('stage5_feature_store_spec', build_stage5_feature_store_spec()),
        ('orchestration_minimal', build_spec()),
    )


def _format_issue(label: str, issue) -> str:
    """Format issue."""
    key = f' key={issue.key}' if issue.key else ''
    return f'{label}: [{issue.level}] {issue.message}{key}'


def _validate_specs(specs: Iterable[Tuple[str, 'PipelineSpec']]) -> Tuple[bool, Tuple[str, ...]]:
    """Validate specs."""
    from di_effect_data.metadata_registry.constants import LEVEL_ERROR
    from di_effect_data.metadata_registry.defaults import DEFAULT_METADATA_REGISTRY

    errors = []
    for label, spec in specs:
        issues = spec.validate(
            registry=DEFAULT_METADATA_REGISTRY,
            strict=True,
            profile='base',
        )
        redundant = [issue for issue in issues if issue.key == 'edges.redundant']
        if redundant:
            errors.extend(_format_issue(label, issue) for issue in redundant)
            continue
        for issue in issues:
            if issue.level == LEVEL_ERROR:
                errors.append(_format_issue(label, issue))
    return (len(errors) == 0), tuple(errors)


def _bootstrap() -> Path:
    """Bootstrap."""
    root_value = str(SCRIPT_ROOT)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)
    with suppress(Exception):
        import sitecustomize  # noqa: F401
    packages_dir = SCRIPT_ROOT / 'packages'
    if packages_dir.is_dir():
        for entry in sorted(packages_dir.iterdir()):
            src = entry / 'src'
            if not src.is_dir():
                continue
            src_value = str(src)
            if src_value not in sys.path:
                sys.path.insert(0, src_value)
    from di_effect_tooling.repo.bootstrap import configure_pycache_prefix

    configure_pycache_prefix(SCRIPT_ROOT)
    return SCRIPT_ROOT


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    script_root = _bootstrap()
    from di_effect_tooling.cli.output import emit_line
    from di_effect_tooling.repo.pythonpath import apply_sys_path

    apply_sys_path(script_root)
    with tempfile.TemporaryDirectory() as tmpdir:
        specs = _collect_specs(Path(tmpdir))
    ok, errors = _validate_specs(specs)
    if ok:
        emit_line('OK: pipeline specs validated under strict profile.')
        return 0
    emit_line('ERROR: pipeline spec validation failed:', file=sys.stderr)
    for item in errors:
        emit_line(f' - {item}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
