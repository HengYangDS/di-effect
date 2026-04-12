#!/usr/bin/env python
"""Promote preserved local state back into productive task work.

Responsibility: Restore preserved dirty task state into a productive `task/*` branch while
retiring the preserved source branch.
Usage: Run via ``python -m scripts.git.promote_preserved_task_worktree <task-branch>`` from the
primary or another linked checkout.
Boundary: Delegates reconciliation, promotion, and source retirement semantics to repo-local
helpers.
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
from di_effect_tooling.repo.preserved_local_state import promote_preserved_task_worktree
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Promote preserved local state into a productive task branch.',
    add_completion=False,
)

_SOURCE_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH',
    help='Preserved task branch or suffix whose dirty local state should resume productive work.',
)
_BRANCH_OPTION = typer.Option(
    None,
    '--branch',
    help='Target productive task branch or suffix (default: collapsed task identity).',
)
_PATH_OPTION = typer.Option(
    None,
    '--path',
    help='Explicit target worktree path override.',
)
_BASE_REF_OPTION = typer.Option(
    None,
    '--base-ref',
    help='Explicit target branch base ref override.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)
_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete the retired preserved source ref after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    source_branch: str = _SOURCE_BRANCH_ARGUMENT,
    branch: Optional[str] = _BRANCH_OPTION,
    path: Optional[str] = _PATH_OPTION,
    base_ref: Optional[str] = _BASE_REF_OPTION,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Promote one preserved task worktree back into productive task work."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        source_branch=source_branch,
        branch=branch,
        path=path,
        base_ref=base_ref,
        expected_primary_branch=expected_primary_branch,
        delete=delete,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one preserved-state promotion cycle."""
    target_path = resolve_cli_path(getattr(args, 'path', None))
    try:
        result = promote_preserved_task_worktree(
            current_root,
            source_branch=getattr(args, 'source_branch', ''),
            current_root=current_root,
            branch_name=getattr(args, 'branch', None),
            target_path=target_path,
            base_ref=str(getattr(args, 'base_ref', '') or '').strip() or None,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line('Preserved source branch: {0}'.format(result.source_branch))
    emit_line('Promoted task branch: {0}'.format(result.task_branch))
    emit_line('Source worktree: {0}'.format(result.source_worktree_path.as_posix()))
    emit_line('Target worktree: {0}'.format(result.worktree_path.as_posix()))
    emit_line(
        'Transferred scope: {0} tracked path(s), {1} untracked path(s).'.format(
            len(result.scope.tracked_paths),
            len(result.scope.untracked_paths),
        )
    )
    emit_line('Retired preserved source worktree after promotion.')
    emit_line(
        'Retirement archive root: {0}'.format(
            result.retirement_result.archive_result.archive_root.as_posix()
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
