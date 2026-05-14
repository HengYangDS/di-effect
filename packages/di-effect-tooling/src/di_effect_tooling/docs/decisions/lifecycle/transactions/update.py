"""Decision-record transaction command runtime.

Responsibility: provide an explicit dry-run-first transaction surface for semantic ADR/DEC updates.
Usage: invoked by ``di-effect docs decision transaction``.
Boundary: transaction command policy only; update mechanics stay in the canonical update runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.docs.decisions.lifecycle.update as decision_update_runtime
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Plan or apply one semantic decision update through the transaction surface."""
    return decision_update_runtime.run(_transaction_update_args(args))


# ============================================================================
# Private Helpers
# ============================================================================


def _transaction_update_args(args: object) -> RuntimeNamespace:
    apply_update = bool(getattr(args, 'apply', False))
    return RuntimeNamespace(
        record_id=getattr(args, 'record_id', None),
        from_version=getattr(args, 'from_version', None),
        version=getattr(args, 'version', None),
        bump=getattr(args, 'bump', 'minor'),
        change_date=getattr(args, 'change_date', None),
        review_date=getattr(args, 'review_date', None),
        change_class=getattr(args, 'change_class', None),
        authority_delta=getattr(args, 'authority_delta', None),
        impact=getattr(args, 'impact', None),
        evidence=getattr(args, 'evidence', None),
        refresh_derived=getattr(args, 'refresh_derived', True),
        dry_run=not apply_update,
        report_title='Decision transaction',
    )
