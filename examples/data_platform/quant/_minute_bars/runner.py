"""Runner for the minute bar example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.quant._minute_bars.constants import DB_FILENAME
from examples.data_platform.quant._minute_bars.constants import FEATURE_CSV_NAME
from examples.data_platform.quant._minute_bars.constants import OUTPUT_DIRNAME
from examples.data_platform.quant._minute_bars.io import _build_io_manager
from examples.data_platform.quant._minute_bars.pipeline import build_a_share_minute_spec
from examples.data_platform.quant._minute_bars.sqlite import _bootstrap_sqlite

# ============================================================================
# Public API
# ============================================================================


def run_a_share_minute_reference() -> dict[str, object]:
    """Run the minute-feature pipeline and return the execution payload."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        db_path = base_dir / DB_FILENAME
        _bootstrap_sqlite(str(db_path))
        io_manager = _build_io_manager()
        spec = build_a_share_minute_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        output_dir = base_dir / OUTPUT_DIRNAME
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['minute_bars']),
            'feature_rows': len(result.datasets['minute_features']),
            'sinks_written': {
                'features_csv': (output_dir / FEATURE_CSV_NAME).exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_a_share_minute_payload() -> dict[str, object]:
    """Build the demo payload for the minute-feature example."""
    return run_a_share_minute_reference()
