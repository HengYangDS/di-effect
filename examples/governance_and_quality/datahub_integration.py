"""Emit DataHub catalog payloads (A-share sample)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from examples._shared.output import ExampleOutput
from examples.governance_and_quality._datahub_integration.runner import _run_datahub_emit_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = ['_run_datahub_emit_poc']

# ============================================================================
# Private Helpers
# ============================================================================


def _emit_summary(payload: Dict[str, object]) -> None:
    output = ExampleOutput('di-effect.examples.datahub_integration')
    output.payload(
        payload,
        (
            'entries',
            'emit_requested',
            'datahub_available',
            'emitted_count',
            'emit_error',
            'artifacts_dir',
        ),
    )


# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    return _run_datahub_emit_poc()


if __name__ == '__main__':
    _emit_summary(main())
