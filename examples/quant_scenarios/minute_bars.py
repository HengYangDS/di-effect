"""A-share minute bar pipeline (mid-frequency intraday features)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.quant_scenarios._minute_bars.pipeline import build_a_share_minute_poc
from examples.quant_scenarios._minute_bars.runner import build_a_share_minute_payload
from examples.quant_scenarios._minute_bars.runner import run_a_share_minute_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_a_share_minute_payload',
    'build_a_share_minute_poc',
    'run_a_share_minute_poc',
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
    output = ConsoleOutput('di-effect.examples.minute_bars')
    output.items(tuple(payload.items()))


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return build_a_share_minute_payload()


if __name__ == '__main__':
    _emit_summary(main())
