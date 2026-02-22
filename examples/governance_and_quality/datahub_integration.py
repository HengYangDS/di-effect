"""Emit DataHub catalog payloads (A-share sample)."""

# ============================================================================
# Imports
# ============================================================================

from examples.governance_and_quality._datahub_integration.runner import _run_datahub_emit_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = ['_run_datahub_emit_poc']

# ============================================================================
# Main
# ============================================================================


def main() -> None:
    payload = _run_datahub_emit_poc()
    print('entries:', payload['entries'])
    print('emit_requested:', payload['emit_requested'])
    print('datahub_available:', payload['datahub_available'])
    print('emitted_count:', payload['emitted_count'])
    print('emit_error:', payload['emit_error'])
    print('artifacts_dir:', payload['artifacts_dir'])


if __name__ == '__main__':
    main()
