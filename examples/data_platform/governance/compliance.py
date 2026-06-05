"""Data-platform compliance guardrail example.

Responsibility:
    Build redaction, access, cost, and audit-event payloads for A-share data.
Usage:
    Run with ``di-effect repo workflow data-platform examples --example
    examples.data_platform.governance.compliance``.
Boundary:
    Compliance payload proof only; policy enforcement systems stay outside this example.
"""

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


def main() -> dict[str, object]:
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
