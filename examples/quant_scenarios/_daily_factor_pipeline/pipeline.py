"""Pipeline builders for the quant daily factor example.

Responsibility: Build pipeline specs and IO wiring for the quant daily example.
Usage: Imported by orchestration and E2E example modules.
Boundary: Example-only; not part of library APIs.
"""

# ============================================================================
# Imports
# ============================================================================

from examples.quant_scenarios._daily_factor_pipeline._pipeline.io import _build_io_manager
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_cdc_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_load_steps,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.pipelines import (
    _build_quant_daily_pipeline,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.sources import (
    _build_quant_daily_extract_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.sources import (
    _build_quant_daily_sinks,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.sources import (
    _build_quant_daily_source,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import _make_build_cdc_step
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_compute_factor_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import _make_expand_zipper_step
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import _make_merge_zipper_step
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_quality_factor_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_quality_snapshot_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_select_checkpoint_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import _make_select_events_step
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_select_factor_rows_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_select_factor_stats_step,
)
from examples.quant_scenarios._daily_factor_pipeline._pipeline.steps import (
    _make_select_watermark_step,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_build_io_manager',
    '_build_quant_daily_cdc_pipeline',
    '_build_quant_daily_extract_step',
    '_build_quant_daily_load_steps',
    '_build_quant_daily_pipeline',
    '_build_quant_daily_sinks',
    '_build_quant_daily_source',
    '_make_build_cdc_step',
    '_make_compute_factor_step',
    '_make_expand_zipper_step',
    '_make_merge_zipper_step',
    '_make_quality_factor_step',
    '_make_quality_snapshot_step',
    '_make_select_checkpoint_step',
    '_make_select_events_step',
    '_make_select_factor_rows_step',
    '_make_select_factor_stats_step',
    '_make_select_watermark_step',
]
