"""Pre-commit hook settings accessors.

Responsibility: expose pre-commit proof-depth decisions.
Usage: imported by pre-commit hook planning and bootstrap code.
Boundary: pre-commit settings only; runtime and pre-push accessors live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.hooks.settings.reading import read_hook_settings

# ============================================================================
# Public API
# ============================================================================


def hook_pre_commit_proof() -> str:
    """Return the configured pre-commit proof depth."""
    return read_hook_settings().pre_commit_proof


def hook_pre_commit_timing_enforced() -> bool:
    """Return whether pre-commit timing budgets should fail the hook."""
    return read_hook_settings().pre_commit_proof == 'full-root'
