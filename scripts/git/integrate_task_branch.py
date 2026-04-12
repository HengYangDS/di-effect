#!/usr/bin/env python
"""Replay one finished task branch through the dedicated local integration worktree.

Responsibility: Keep the primary checkout pinned to the integration branch while replaying `task/*` work into a dedicated integration worktree and optionally promoting `master`.
Usage: Run via `python -m scripts.git.integrate_task_branch <task-branch>` from any linked checkout.
Boundary: Delegates branch replay and promotion semantics to repo-local integration helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.config import resolve_cli_path
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.task_branch_integration import integrate_task_branch

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Replay one finished task branch through the dedicated local integration worktree for offline/local closure.',
    add_completion=False,
)

_SOURCE_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Task branch suffix or full task/* branch name.',
)
_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit integration-worktree path override.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)
_PROMOTE_MASTER_OPTION = typer.Option(
    False,
    '--promote-master',
    help='Fast-forward the canonical release branch from the integrated dev result.',
)
_PUSH_OPTION = typer.Option(
    False,
    '--push/--no-push',
    help='Push updated integration/release refs after local integration succeeds. Reserved for guarded automation or break-glass accepted-branch publication.',
)


@app.command()
def run(
    ctx: typer.Context,
    source_branch: str = _SOURCE_BRANCH_ARGUMENT,
    path: Optional[str] = _PATH_OPTION,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    promote_master: bool = _PROMOTE_MASTER_OPTION,
    push: bool = _PUSH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Replay one task branch through the dedicated integration worktree."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        source_branch=source_branch,
        path=path,
        expected_primary_branch=expected_primary_branch,
        promote_master=promote_master,
        push=push,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one local-first task-branch integration cycle."""
    target_path = resolve_cli_path(getattr(args, 'path', None))
    try:
        result = integrate_task_branch(
            current_root,
            source_branch=getattr(args, 'source_branch', ''),
            current_root=current_root,
            target_path=target_path,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            promote_release=bool(getattr(args, 'promote_master', False)),
            push=bool(getattr(args, 'push', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line('Integrated task branch: {0}'.format(result.source_branch))
    emit_line('Integration worktree: {0}'.format(result.integration_worktree_path.as_posix()))
    emit_line('Replay commits: {0}'.format(len(result.replayed_commits)))
    if result.promoted_release_branch:
        emit_line('Promoted release branch: {0}'.format(result.promoted_release_branch))
    if result.pushed_refs:
        emit_line('Pushed refs: {0}'.format(', '.join(result.pushed_refs)))
    emit_line(
        'Primary checkout remains on {0}: {1}'.format(
            result.primary_status.expected_branch,
            result.primary_status.primary_worktree.path.as_posix(),
        )
    )
    return 0
<<<<<<< HEAD
||||||| cdf0a5b61


def _resolve_target_path(raw_path: Optional[str]) -> Optional[Path]:
    """Resolve one optional target path override."""
    token = str(raw_path or '').strip()
    if not token:
        return None
    candidate = Path(token).expanduser()
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate).resolve()
    return candidate.resolve()


=======


>>>>>>> dev
# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
