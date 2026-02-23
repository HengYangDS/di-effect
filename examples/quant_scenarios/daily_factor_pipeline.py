"""Quant daily E2E pipeline example entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from examples._shared.output import ExampleOutput
from examples.quant_scenarios._daily_factor_pipeline.e2e import _build_quant_daily_e2e_payload

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    output = ExampleOutput('di-effect.examples.daily_factor_pipeline')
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
    return _build_quant_daily_e2e_payload()


if __name__ == '__main__':
    _emit_summary(main())
