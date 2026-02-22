"""Binlog CDC -> PIT (zipper) PoC for the data platform DSL (multi-table)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from examples.cdc_and_pit._binlog_realtime.pipeline import build_binlog_cdc_poc
from examples.cdc_and_pit._binlog_realtime.runner import run_binlog_cdc_demo

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_binlog_cdc_poc',
    'run_binlog_cdc_demo',
]

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    payload = run_binlog_cdc_demo()
    return payload


if __name__ == '__main__':
    payload = main()
    print('sinks_written:', payload['sinks_written'])
    print(payload['mermaid'])
