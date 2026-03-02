"""Quant daily E2E pipeline example entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.quant_scenarios._daily_factor_pipeline.e2e import _build_quant_daily_e2e_payload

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
    output = ConsoleOutput('di-effect.examples.daily_factor_pipeline')
    output.payload(
        payload,
        (
            'name',
            'rows_in',
            'cdc_events',
            'zipper_rows',
            'factor_rows',
            'sinks_written',
            'dolphindb',
        ),
    )
    output.block(payload['mermaid'])


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _build_quant_daily_e2e_payload()


if __name__ == '__main__':
    _emit_summary(main())
