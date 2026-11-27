"""Data-platform daily factor E2E example.

Responsibility:
    Build the opt-in daily factor pipeline payload for CDC, PIT, factor, and sink proof.
Usage:
    Run with ``python -m examples.data_platform.quant.daily_factor_pipeline`` (opt-in e2e; needs
    the integration dependencies and services).
Boundary:
    Opt-in local E2E payload only; provider engines and external services are not default support.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._daily_factor_pipeline._e2e.runners import (
    _build_quant_daily_e2e_payload,
)

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return _build_quant_daily_e2e_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == "__main__":
    emit_payload_summary(
        "di-effect.examples.daily_factor_pipeline",
        main(),
        keys=(
            "name",
            "rows_in",
            "cdc_events",
            "zipper_rows",
            "factor_rows",
            "sinks_written",
            "dolphindb",
        ),
        blocks=("mermaid",),
    )
