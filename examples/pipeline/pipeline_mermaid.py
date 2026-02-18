"""Minimal pipeline export example (Mermaid, A-share)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.pipeline.plan import export_mermaid
from di_effect_data.pipeline.steps import pipeline
from di_effect_data.pipeline.steps import step

# ============================================================================
# Helpers
# ============================================================================


@step
def extract_bars() -> int:
    return 1


@step
def compute_factors(value: int) -> int:
    return value + 1


def build_mermaid() -> str:
    spec = pipeline('a_share_etl').steps(extract_bars, compute_factors).build()
    return export_mermaid(spec)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    build_mermaid()
