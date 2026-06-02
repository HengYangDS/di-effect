"""Shared-worktree single-writer CLI.

Responsibility: keep one active local writer lease per checkout root.
Usage: invoke via `di-effect repo check worktree single-writer`.
Boundary: local process inspection and check reporting only; never mutates repo state.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.result.status import StatusCheckResult
from di_effect_tooling.cli.reporting.checks.result.status import run_status_check
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.control_plane.runtime.sessions import (
    describe_shared_checkout_session_diagnostics,
)
from di_effect_tooling.repo.control_plane.runtime.sessions import (
    describe_shared_checkout_writer_conflict,
)
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'Shared worktree single-writer isolation'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.check.worktree.single-writer')
CHECK_HINT = (
    'Keep one active writer lease per checkout root. Close, release, or move the active lease holder '
    'into a separate linked task worktree; stale lease takeover is explicit and this read-only check '
    'never terminates processes.'
)
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Check that one checkout root has at most one active local agent session.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run_command(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the worktree single-writer check."""
    args = prepare_cyclopts_callback_args(locals(), explicit_options=_EXPLICIT_OPTIONS)
    return run(args)


# ============================================================================
# Public API
# ============================================================================


def run(_args: object) -> int:
    """Run the worktree single-writer check from a prepared namespace."""
    return _run(root=repo_root(), env=os.environ)


# ============================================================================
# Private Helpers
# ============================================================================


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
        detail = f'{detail}; {diagnostics}'
    return StatusCheckResult(
        status='pass',
        detail=detail,
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
