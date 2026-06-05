"""A-share mid/low-frequency PIT example (three-statement fundamentals)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.quant._fundamental_pit.runner import build_a_share_fundamental_payload

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_a_share_fundamental_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary('di-effect.examples.fundamental_pit', main(), all_items=True)
