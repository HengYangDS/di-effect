"""Stage 4 compliance + cost guardrails PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.data_platform.governance._compliance.runner import (
    build_stage4_compliance_payload_summary,
)

# ============================================================================
# Main
# ============================================================================


def main() -> object:
    """Run the example."""
    return build_stage4_compliance_payload_summary()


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
