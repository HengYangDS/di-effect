"""Runner for the tick snapshot example."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import tempfile
from pathlib import Path

from di_effect_data.io.runtime.execution.pipeline import run_pipeline_with_io
from di_effect_data.pipeline.plan.render import export_mermaid
from examples.data_platform.quant._tick_snapshot.constants import FEATURES_FILENAME
from examples.data_platform.quant._tick_snapshot.constants import OUTPUT_DIRNAME
from examples.data_platform.quant._tick_snapshot.files import _bootstrap_files
from examples.data_platform.quant._tick_snapshot.io import _build_io_manager
from examples.data_platform.quant._tick_snapshot.pipeline import build_a_share_tick_snapshot_spec

# ============================================================================
# Public API
# ============================================================================


def run_a_share_tick_snapshot_reference() -> dict[str, object]:
    """Run the tick snapshot pipeline and return the execution payload."""
    tmpdir = tempfile.mkdtemp()
    base_dir = Path(tmpdir)
    try:
        _bootstrap_files(base_dir)
        io_manager = _build_io_manager()
        spec = build_a_share_tick_snapshot_spec(base_dir)
        result = run_pipeline_with_io(spec, io_manager)
        output_dir = base_dir / OUTPUT_DIRNAME
        return {
            'name': spec.name,
            'edges': spec.edges,
            'mermaid': export_mermaid(spec),
            'rows_in': len(result.datasets['ticks']),
            'feature_rows': len(result.datasets['micro_features']),
            'sinks_written': {
                'micro_features_csv': (output_dir / FEATURES_FILENAME).exists(),
            },
        }
    finally:
        shutil.rmtree(str(base_dir), ignore_errors=True)


def build_a_share_tick_snapshot_payload() -> dict[str, object]:
    """Build the demo payload for the tick snapshot example."""
    return run_a_share_tick_snapshot_reference()
