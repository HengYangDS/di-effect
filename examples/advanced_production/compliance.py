"""Stage 4 compliance + cost guardrails PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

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
# Main
# ============================================================================


def main() -> int:
    payload = build_stage4_compliance_payload_summary()
    print('redacted_rows:', payload['redacted_rows'])
    print('access:', payload['access'])
    print('cost:', payload['cost'])
    print('audit_events:', payload['audit_events'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
