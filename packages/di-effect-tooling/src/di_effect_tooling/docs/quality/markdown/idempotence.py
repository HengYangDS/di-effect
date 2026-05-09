"""Markdown format idempotence runtime.

Responsibility: expose the markdown formatter idempotence scan.
Usage: run from public env-plane commands after canonical host-env convergence.
Boundary: scan dispatch only; markdown parsing and host-env convergence live in owner modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.docs.quality.scan_runtime import run_simple_scan

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run the command workflow."""
    return run_simple_scan(args, title='Markdown format idempotence')
