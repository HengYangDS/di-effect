"""Pipeline steps for the DolphinDB memmap example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.dsl.steps import step

# ============================================================================
# Public API
# ============================================================================


@step(name="scale_factors", inputs=("factors_raw",), outputs=("factors_scaled",))
def scale_factors(rows: object) -> object:
    """Scale factors for the memmap output."""
    return rows * 2.0
