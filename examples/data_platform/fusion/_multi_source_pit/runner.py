"""Runner for the multi-source PIT example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform._runtime._artifact_io import write_csv
from examples.data_platform.fusion._multi_source_pit.constants import CHECKPOINT_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import CSV_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import DB_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import METRICS_FILENAME
from examples.data_platform.fusion._multi_source_pit.constants import ZIPPER_FILENAME
from examples.data_platform.fusion._multi_source_pit.io import _build_io_manager
from examples.data_platform.fusion._multi_source_pit.pipeline import build_multi_source_pit_spec
from examples.data_platform.fusion._multi_source_pit.sources import _bootstrap_sqlite
from examples.data_platform.fusion._multi_source_pit.sources import _build_source_rows

# ============================================================================
# Private Helpers
# ============================================================================


def _run_multi_source_pit_etl() -> dict[str, object]:
    """Run multi source pit etl."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        rdbms_rows, csv_rows, faker_used = _build_source_rows()
        _bootstrap_sqlite(str(base_dir / DB_FILENAME), rdbms_rows)
        write_csv(base_dir / CSV_FILENAME, csv_rows)

        io_manager = _build_io_manager()
        spec = build_multi_source_pit_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        zipper_rows = result.datasets.get('bars_zipper') or []
        metrics = result.datasets.get('cdc_metrics') or {}
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': {'rdbms': len(rdbms_rows), 'csv': len(csv_rows)},
            'cdc_events': len(result.datasets.get('bars_cdc') or []),
            'zipper_rows': len(zipper_rows),
            'metrics': metrics,
            'rows_out': {
                'load_zipper': result.results.get('load_zipper'),
                'load_checkpoint': result.results.get('load_checkpoint'),
                'load_metrics': result.results.get('load_metrics'),
            },
            'sinks_written': {
                'dolphindb': (base_dir / ZIPPER_FILENAME).exists(),
                'checkpoint': (base_dir / CHECKPOINT_FILENAME).exists(),
                'metrics': (base_dir / METRICS_FILENAME).exists(),
            },
            'faker_used': faker_used,
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def _build_multi_source_pit_payload() -> dict[str, object]:
    """Build multi source pit payload."""
    payload = _run_multi_source_pit_etl()
    payload['steps'] = (
        'extract_rdbms',
        'extract_csv',
        'normalize_events',
        'select_events',
        'select_metrics',
        'merge_zipper',
        'select_zipper',
        'select_checkpoint',
        'load_zipper',
        'load_checkpoint',
        'load_metrics',
    )
    return payload
