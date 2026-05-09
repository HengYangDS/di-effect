"""Quant daily E2E pipeline example entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.quant_scenarios._daily_factor_pipeline._e2e.runners import (
    _build_quant_daily_e2e_payload,
)

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
    return _build_quant_daily_e2e_payload()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.daily_factor_pipeline',
        main(),
        keys=(
            'name',
            'rows_in',
            'cdc_events',
            'zipper_rows',
            'factor_rows',
            'sinks_written',
            'dolphindb',
        ),
        blocks=('mermaid',),
    )
