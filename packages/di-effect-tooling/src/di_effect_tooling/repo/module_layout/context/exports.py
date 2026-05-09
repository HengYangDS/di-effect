"""Module-layout export-policy context helpers."""

# ============================================================================
# Public API
# ============================================================================


def context_exports_policy(policy: dict, context: str) -> str:
    """Return the repository export-surface policy.

    Export sections and ``__all__`` declarations are legacy shell machinery in this
    repository. Concrete modules expose behavior by their definitions; package
    boundaries stay docstring-only.
    """
    _ = (policy, context)
    return 'forbidden'
