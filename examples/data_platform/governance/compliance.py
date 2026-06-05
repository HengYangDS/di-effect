"""Compliance and cost guardrail example for A-share data."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.governance._compliance.runner import (
    build_compliance_guardrail_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_compliance_guardrail_payload_summary()


# ============================================================================
# Entrypoint
# ============================================================================

if __name__ == '__main__':
    emit_payload_summary(
        'di-effect.examples.compliance',
        main(),
        keys=(
            'redacted_rows',
            'access',
            'cost',
            'audit_events',
        ),
    )
