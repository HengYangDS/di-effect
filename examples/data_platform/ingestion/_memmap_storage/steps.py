"""Pipeline steps for the memmap storage example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Public API
# ============================================================================


@step(name="scale_array", inputs=("raw",), outputs=("scaled",))
def scale_array(data: object) -> object:
    """Scale array values by a constant factor."""
    return data * 2.0
