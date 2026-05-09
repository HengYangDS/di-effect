"""Stage 4 compliance + cost guardrails PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_stdlib.logging.output import emit_payload_summary
from examples.advanced_production._compliance.runner import build_stage4_compliance_payload_summary

# ============================================================================
# Main
# ============================================================================


def main() -> Dict[str, object]:
    """Build the example summary payload."""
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
