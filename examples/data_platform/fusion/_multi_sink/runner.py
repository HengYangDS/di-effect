"""Runner for the multi-sink example."""

# ============================================================================
# Imports
# ============================================================================

import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform._runtime._artifact_io import write_csv
from examples.data_platform.fusion._multi_sink.constants import FEATURES_CSV_FILENAME
from examples.data_platform.fusion._multi_sink.constants import FEATURES_JSON_FILENAME
from examples.data_platform.fusion._multi_sink.constants import SOURCE_FILENAME
from examples.data_platform.fusion._multi_sink.io import _build_io_manager
from examples.data_platform.fusion._multi_sink.pipeline import build_multi_sink_spec

# ============================================================================
# Private Helpers
# ============================================================================


def _run_multi_sink_etl() -> dict[str, object]:
    """Run multi sink etl."""
    with tempfile.TemporaryDirectory() as tmpdir:
        base_dir = Path(tmpdir)
        source_path = base_dir / SOURCE_FILENAME
        write_csv(
            source_path,
            [
                {'trade_date': '2026-01-02', 'symbol': '600000.SH', 'open': 10.0, 'close': 10.5},
                {'trade_date': '2026-01-02', 'symbol': '000001.SZ', 'open': 12.0, 'close': 12.6},
            ],
        )
        io_manager = _build_io_manager()
        spec = build_multi_sink_spec(base_dir)
        run_result = run_pipeline_with_io(spec, io_manager)
        csv_path = base_dir / FEATURES_CSV_FILENAME
        json_path = base_dir / FEATURES_JSON_FILENAME
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(run_result.datasets['bars_raw']),
            'rows_out': {
                'load_csv': run_result.results.get('load_csv'),
                'load_json': run_result.results.get('load_json'),
            },
            'sinks_written': {
                'csv': csv_path.exists(),
                'json': json_path.exists(),
            },
        }


def _build_multi_sink_payload() -> dict[str, object]:
    """Build multi sink payload."""
    payload = _run_multi_sink_etl()
    payload['steps'] = (
        'extract_bars',
        'transform_bars',
        'load_csv',
        'load_json',
    )
    return payload
