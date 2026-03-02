"""Stage 4 compliance + cost guardrails PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import ConsoleOutput
from examples.advanced_production._compliance.runner import build_stage4_compliance_payload
from examples.advanced_production._compliance.runner import build_stage4_compliance_payload_summary

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_stage4_compliance_payload',
    'build_stage4_compliance_payload_summary',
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
    output = ConsoleOutput('di-effect.examples.compliance')
    output.payload(
        payload,
        (
            'redacted_rows',
            'access',
            'cost',
            'audit_events',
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
    return build_stage4_compliance_payload_summary()


if __name__ == '__main__':
    _emit_summary(main())
