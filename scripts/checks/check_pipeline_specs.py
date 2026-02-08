"""Validate example pipeline specs under strict policy rules."""

import os
import sys
import tempfile
from pathlib import Path
from typing import Iterable
from typing import Tuple

SCRIPT_ROOT = Path(__file__).resolve().parents[2]
if str(SCRIPT_ROOT) not in sys.path:
    sys.path.insert(0, str(SCRIPT_ROOT))

sys.dont_write_bytecode = True
_PYCACHE_ROOT = SCRIPT_ROOT / 'var' / 'cache' / 'pycache'
if hasattr(sys, 'pycache_prefix') and sys.version_info < (3, 14):
    if sys.pycache_prefix:
        sys.dont_write_bytecode = False
    else:
        try:
            _PYCACHE_ROOT.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        else:
            try:
                sys.pycache_prefix = str(_PYCACHE_ROOT)
            except Exception:
                pass
            else:
                sys.dont_write_bytecode = False


from scripts._shared._script_utils import build_pythonpath  # noqa: E402
from scripts._shared._script_utils import repo_root  # noqa: E402


def _apply_local_pythonpath() -> None:
    root = repo_root()
    for path in build_pythonpath(root).split(os.pathsep):
        if path and path not in sys.path:
            sys.path.insert(0, path)


_apply_local_pythonpath()

from di_effect_data.metadata import DEFAULT_METADATA_REGISTRY  # noqa: E402
from di_effect_data.metadata import LEVEL_ERROR  # noqa: E402
from di_effect_data.pipeline import PipelineSpec  # noqa: E402
from examples.data_platform.cdc.binlog_cdc_pit_poc import build_binlog_cdc_poc
from examples.data_platform.cdc.cdc_pit_poc import build_cdc_pit_poc
from examples.data_platform.ingestion.db_object_store_poc import build_db_to_object_store_poc
from examples.data_platform.ingestion.db_object_store_poc import build_object_store_to_db_poc
from examples.data_platform.fusion.multi_sink_poc import build_multi_sink_poc
from examples.data_platform.fusion.multi_source_fusion_poc import build_multi_source_poc
from examples.data_platform.fusion.multi_source_pit_poc import build_multi_source_pit_poc
from examples.data_platform.e2e.quant_daily_e2e import build_quant_daily_airflow_pipeline
from examples.data_platform.ingestion.rdbms_poc import build_rdbms_poc
from examples.data_platform.stages.stage1_monitoring_poc import build_stage1_monitoring_spec
from examples.data_platform.stages.stage2_governance_poc import build_stage2_governance_spec
from examples.data_platform.stages.stage3_streaming_poc import build_stage3_streaming_spec
from examples.data_platform.stages.stage5_feature_store_poc import build_stage5_feature_store_spec
from examples.orchestration.orchestration_minimal import build_spec


def _collect_specs(base_dir: Path) -> Tuple[Tuple[str, PipelineSpec], ...]:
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
    key = f' key={issue.key}' if issue.key else ''
    return f'{label}: [{issue.level}] {issue.message}{key}'


def _validate_specs(specs: Iterable[Tuple[str, PipelineSpec]]) -> Tuple[bool, Tuple[str, ...]]:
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
