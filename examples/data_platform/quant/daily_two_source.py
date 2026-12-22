"""Data-platform daily two-source compare example.

Responsibility:
    Compare two vendor sources for daily bars, block on a conflict, correct it and rerun.
Usage:
    Run with ``python -m examples.data_platform.quant.daily_two_source``.
Boundary:
    Local contract, claims and compare payload proof only; no storage or vendor service.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._daily_two_source.runner import build_daily_two_source_payload

# ============================================================================
# Main
# ============================================================================


def main() -> dict[str, object]:
    """Run the example."""
    return build_daily_two_source_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == "__main__":
    emit_payload_summary("di-effect.examples.daily_two_source", main(), all_items=True)
