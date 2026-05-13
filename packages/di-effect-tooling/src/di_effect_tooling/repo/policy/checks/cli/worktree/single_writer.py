"""Shared-worktree single-writer CLI.

Responsibility: keep one active local writer lease per checkout root.
Usage: invoke via `di-effect repo check worktree single-writer`.
Boundary: local process inspection and check reporting only; never mutates repo state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.result.status import StatusCheckResult
from di_effect_tooling.cli.reporting.checks.result.status import run_status_check
from di_effect_tooling.cli.runtime_support.command import build_prepared_command_entrypoint
from di_effect_tooling.repo.control_plane.runtime.sessions import (
    describe_shared_checkout_session_diagnostics,
)
from di_effect_tooling.repo.control_plane.runtime.sessions import (
    describe_shared_checkout_writer_conflict,
)
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Shared worktree single-writer isolation'
CHECK_HINT = (
    'Keep one active writer lease per checkout root. Close, release, or move the active lease holder '
    'into a separate linked task worktree; stale lease takeover is explicit and this read-only check '
    'never terminates processes.'
)
app, run, _run_app = build_prepared_command_entrypoint(
    app_help='Check that one checkout root has at most one active local agent session.',
    runner_attr='_run_worktree_single_writer_check',
    namespace=globals(),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _run_worktree_single_writer_check(_args: object) -> int:
    return _run(root=repo_root(), env=os.environ)


def _run(*, root: Path, env: Mapping[str, str]) -> int:
    return run_status_check(CHECK_TITLE, _evaluate, root=root, env=env, hint=CHECK_HINT)


def _evaluate(*, root: Path, env: Mapping[str, str]) -> StatusCheckResult:
    if is_hosted_ci_environment(env):
        return StatusCheckResult(
            status='skip',
            detail='hosted CI checkouts are ephemeral and do not carry local agent-session conflicts',
        )
    conflict = describe_shared_checkout_writer_conflict(root)
    if conflict:
        return StatusCheckResult(status='fail', issues=(conflict,))
    diagnostics = describe_shared_checkout_session_diagnostics(root)
    detail = 'validated no conflicting active writer leases'
    if diagnostics:
        detail = '{}; {}'.format(detail, diagnostics)
    return StatusCheckResult(
        status='pass',
        detail=detail,
    )


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    return _run_app(argv)
