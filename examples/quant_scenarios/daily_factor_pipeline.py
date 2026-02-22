"""Quant daily E2E pipeline example entrypoint."""

# ============================================================================
# Imports
# ============================================================================

from examples.quant_scenarios._daily_factor_pipeline.e2e import _build_quant_daily_e2e_payload

# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = _build_quant_daily_e2e_payload()
    print('name:', payload['name'])
    print('rows_in:', payload['rows_in'])
    print('cdc_events:', payload['cdc_events'])
    print('zipper_rows:', payload['zipper_rows'])
    print('factor_rows:', payload['factor_rows'])
    print('sinks_written:', payload['sinks_written'])
    print('dolphindb:', payload['dolphindb'])
    print(payload['mermaid'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
