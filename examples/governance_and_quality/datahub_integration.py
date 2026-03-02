"""Emit DataHub catalog payloads (A-share sample)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.governance_and_quality._datahub_integration.runner import _run_datahub_emit_poc

# ============================================================================
# Exports
# ============================================================================

__all__ = ['_run_datahub_emit_poc']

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
    output = ConsoleOutput('di-effect.examples.datahub_integration')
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
    """Build the example summary payload.

    Returns:
        Dict[str, object]: Summary payload for console output.
    """
    return _run_datahub_emit_poc()


if __name__ == '__main__':
    _emit_summary(main())
