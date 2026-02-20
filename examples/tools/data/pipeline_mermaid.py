"""Tools Layer: Pipeline Mermaid Export.

Architecture Layer: Tools (Composition Utilities)
Tool: Export pipeline to Mermaid diagram format
Reference: di-effect-data pipeline DSL

Run: python -m examples.tools.data.pipeline_mermaid
"""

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
