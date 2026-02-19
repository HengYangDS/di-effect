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
    """Internal helper for bootstrap."""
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
    """Internal helper for collect specs."""
    from examples.data_platform.cdc.binlog_cdc_pit_poc import build_binlog_cdc_poc  # noqa: I001
    from examples.data_platform.cdc.cdc_pit_poc import build_cdc_pit_poc
    from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_airflow_pipeline
    from examples.data_platform.fusion.multi_sink_poc import build_multi_sink_poc
    from examples.data_platform.fusion.multi_source_fusion_poc import build_multi_source_poc
    from examples.data_platform.fusion.multi_source_pit_poc import build_multi_source_pit_poc
    from examples.data_platform.ingestion.db_object_store_poc import (
        build_db_to_object_store_poc,
        build_object_store_to_db_poc,
    )
    from examples.data_platform.ingestion.rdbms_poc import build_rdbms_poc
    from examples.data_platform.stages.stage1_monitoring_poc import build_stage1_monitoring_spec
    from examples.data_platform.stages.stage2_governance_poc import build_stage2_governance_spec
    from examples.data_platform.stages.stage3_streaming_poc import build_stage3_streaming_spec
    from examples.data_platform.stages.stage5_feature_store_poc import (
        build_stage5_feature_store_spec,
    )
    from examples.orchestration.orchestration_minimal import build_spec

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
    """Internal helper for format issue."""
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


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    raise SystemExit(main())
