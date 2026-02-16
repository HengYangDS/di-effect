"""Minimal pipeline export example (Mermaid, A-share)."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_data.pipeline as pipeline_module

# ============================================================================
# Helpers
# ============================================================================


@pipeline_module.step
def extract_bars() -> int:
    return 1


@pipeline_module.step
def compute_factors(value: int) -> int:
    return value + 1


def build_mermaid() -> str:
    spec = pipeline_module.pipeline('a_share_etl').steps(extract_bars, compute_factors).build()
    return pipeline_module.export_mermaid(spec)


# ============================================================================
# Main
# ============================================================================

if __name__ == '__main__':
    build_mermaid()
