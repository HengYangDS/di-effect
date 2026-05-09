"""Pre-push hook settings accessors.

Responsibility: expose pre-push proof, skip, branch-bypass, and timing decisions.
Usage: imported by pre-push hook entrypoints and runtime bootstrap code.
Boundary: pre-push settings only; runtime and pre-commit accessors live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.hooks.settings.hints import hook_hint
from di_effect_tooling.repo.hooks.settings.reading import read_hook_settings

# ============================================================================
# Public API
# ============================================================================


def hook_pre_push_mode() -> str:
    """Return the configured pre-push stage mode."""
    return read_hook_settings().pre_push_mode


def hook_pre_push_proof() -> str:
    """Return the configured pre-push proof depth."""
    return read_hook_settings().pre_push_proof


def hook_pre_push_branch_bypassed() -> bool:
    """Return whether pre-push bypasses restricted-branch publication checks."""
    return read_hook_settings().pre_push_branch_bypassed


def hook_pre_push_skip_requested() -> bool:
    """Return whether pre-push is skipped entirely."""
    return read_hook_settings().pre_push_skip_requested


def hook_pre_push_branch_bypass_hint() -> str:
    """Return the shell hint that enables branch-publication bypass for active proof depth."""
    settings = read_hook_settings()
    if settings.pre_push_mode.endswith('/branch'):
        return hook_hint('push', settings.pre_push_mode)
    return hook_hint('push', f'{settings.pre_push_proof}/branch')


def hook_pre_push_timing_enforced() -> bool:
    """Return whether pre-push timing budgets should fail the hook."""
    return read_hook_settings().pre_push_proof == 'strict'
