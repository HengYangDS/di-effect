"""Autonomy rollout validation scope helpers.

Responsibility: normalize validation scope flags for rollout command assembly.
Usage: import from rollout validation command and focused tests.
Boundary: argument interpretation only; no command execution.
"""

# ============================================================================
# Public API
# ============================================================================


def run_changed_tests_enabled(args: object) -> bool:
    """Return whether changed-test execution is enabled."""
    return bool(getattr(args, 'run_changed_tests', False))
