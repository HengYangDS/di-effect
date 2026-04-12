#!/usr/bin/env python
"""Archive local task-branch refs into preservation bundles.

Responsibility: Preserve local ``task/*`` refs into off-repo bundles and optionally delete the refs
after verification succeeds.
Usage: Run via ``python -m scripts.git.archive_task_branch_refs <task-branch>...`` from any linked
checkout.
Boundary: Delegates archive and deletion semantics to repo-local branch archive helpers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import List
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
from di_effect_tooling.repo.task_branch_archive import archive_task_branch_refs

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Archive local task/* refs into off-repo preservation bundles.',
    add_completion=False,
)

_BRANCHES_ARGUMENT = typer.Argument(
    ...,
    metavar='TASK_BRANCH...',
    help='One or more task branch suffixes or full task/* branch names.',
)
_ARCHIVE_ROOT_OPTION = typer.Option(
    None,
    '--archive-root',
    help='Explicit archive batch root override.',
)
_EXPECTED_PRIMARY_BRANCH_OPTION = typer.Option(
    None,
    '--expected-primary-branch',
    help='Override the expected primary integration branch (default: dev).',
)
_DELETE_OPTION = typer.Option(
    False,
    '--delete',
    help='Delete local task refs after archive + bundle verification succeed.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch_names: List[str] = _BRANCHES_ARGUMENT,
    archive_root: Optional[str] = _ARCHIVE_ROOT_OPTION,
    expected_primary_branch: Optional[str] = _EXPECTED_PRIMARY_BRANCH_OPTION,
    delete: bool = _DELETE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Archive one or more local task refs."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        branch_names=list(branch_names),
        archive_root=archive_root,
        expected_primary_branch=expected_primary_branch,
        delete=delete,
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args: SimpleNamespace, *, current_root: Path) -> int:
    """Run one task-branch archive cycle."""
    resolved_archive_root = resolve_cli_path(getattr(args, 'archive_root', None))
    try:
        result = archive_task_branch_refs(
            current_root,
            branch_names=getattr(args, 'branch_names', ()),
            current_root=current_root,
            archive_root=resolved_archive_root,
            expected_primary_branch=str(getattr(args, 'expected_primary_branch', '') or '').strip()
            or None,
            delete=bool(getattr(args, 'delete', False)),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line('Archive root: {0}'.format(result.archive_root.as_posix()))
    emit_line('Archived task refs: {0}'.format(len(result.archived_refs)))
    for item in result.archived_refs:
        emit_line('Archived {0}: {1}'.format(item.branch_name, item.bundle_path.as_posix()))
    if result.archived_refs and all(item.deleted for item in result.archived_refs):
        emit_line(
            'Deleted local refs: {0}'.format(
                ', '.join(item.branch_name for item in result.archived_refs)
            )
        )
    else:
        emit_line('Local refs preserved; re-run with --delete to remove them.')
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
