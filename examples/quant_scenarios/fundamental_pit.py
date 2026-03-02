"""A-share mid/low-frequency PIT example (three-statement fundamentals)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.quant_scenarios._fundamental_pit.pipeline import build_a_share_fundamental_pit_poc
from examples.quant_scenarios._fundamental_pit.runner import build_a_share_fundamental_payload
from examples.quant_scenarios._fundamental_pit.runner import run_a_share_fundamental_pit

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_a_share_fundamental_payload',
    'build_a_share_fundamental_pit_poc',
    'run_a_share_fundamental_pit',
]

# ============================================================================
# Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    """Emit a summary payload to console output.

    Args:
        payload: Summary payload to render.

    Notes:
        Private helper for example output.
    """
    output = ConsoleOutput('di-effect.examples.fundamental_pit')
    output.items(tuple(payload.items()))


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return build_a_share_fundamental_payload()


if __name__ == '__main__':
    _emit_summary(main())
