"""Validate example pipeline specs under strict policy rules."""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
import tempfile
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


def _bootstrap() -> None:
    """Bootstrap."""
    if str(SCRIPT_ROOT) not in sys.path:
        sys.path.insert(0, str(SCRIPT_ROOT))
    from scripts._shared._bootstrap import configure_pycache_prefix
    from scripts._shared._script_utils import build_pythonpath
    from scripts._shared._script_utils import repo_root

    configure_pycache_prefix(SCRIPT_ROOT)
    root = repo_root()
    for path in build_pythonpath(root).split(os.pathsep):
        if path and path not in sys.path:
            sys.path.insert(0, path)


def _collect_specs(base_dir: Path) -> Tuple[Tuple[str, 'PipelineSpec'], ...]:
    """Return collect specs."""
    from examples.advanced_production.feature_store import build_stage5_feature_store_spec  # noqa: I001
    from examples.advanced_production.governance import build_stage2_governance_spec
    from examples.advanced_production.monitoring import build_stage1_monitoring_spec
    from examples.advanced_production.streaming import build_stage3_streaming_spec
    from examples.cdc_and_pit.binlog_realtime import build_binlog_cdc_poc
    from examples.cdc_and_pit.cdc_to_pit import build_cdc_pit_poc
    from examples.data_fusion.multi_sink import build_multi_sink_poc
    from examples.data_fusion.multi_source_fusion import build_multi_source_poc
    from examples.data_fusion.multi_source_pit import build_multi_source_pit_poc
    from examples.data_ingestion.hybrid_storage import (
        build_db_to_object_store_poc,
        build_object_store_to_db_poc,
    )
    from examples.data_ingestion.rdbms_connector import build_rdbms_poc
    from examples.dsl_and_pipelines.pipeline import build_spec
    from examples.quant_scenarios.daily_factor_pipeline import build_quant_daily_airflow_pipeline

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
        ('quant_daily_airflow_pipeline', build_quant_daily_airflow_pipeline()),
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


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    _bootstrap()
    with tempfile.TemporaryDirectory() as tmpdir:
        specs = _collect_specs(Path(tmpdir))
    ok, errors = _validate_specs(specs)
    if ok:
        print('OK: pipeline specs validated under strict profile.')
        return 0
    print('ERROR: pipeline spec validation failed:', file=sys.stderr)
    for item in errors:
        print(f' - {item}', file=sys.stderr)
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
