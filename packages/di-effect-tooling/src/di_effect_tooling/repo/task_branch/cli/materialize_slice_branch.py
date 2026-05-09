"""Materialize one local integration branch from a pathspec-defined slice.

Responsibility: expose slice-branch materialization as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, summary rendering, and delegation to materialization helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.config import resolve_cli_path
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.task_branch.materialization import materialize_slice_branch

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Materialize one local integration branch from a pathspec-defined slice.',
    add_completion=False,
)

_BRANCH_ARGUMENT = typer.Argument(
    ...,
    metavar='BRANCH',
    help='Local slice branch name or suffix. Bare suffixes normalize under integration/.',
)

_PATHSPEC_OPTION = typer.Option(
    ...,
    '--pathspec-file',
    help='LF-delimited pathspec manifest used to populate the temporary index.',
)

_MESSAGE_OPTION = typer.Option(
    ...,
    '--message',
    help='Commit subject line for the generated slice commit.',
)

_BODY_OPTION = typer.Option(
    None,
    '--body-line',
    help='Optional commit body line (repeatable).',
)

_PARENT_OPTION = typer.Option(
    'HEAD',
    '--parent-ref',
    help='Parent ref used for the generated commit.',
)


@app.command()
def run(
    ctx: typer.Context,
    branch: str = _BRANCH_ARGUMENT,
    pathspec_file: str = _PATHSPEC_OPTION,
    message: str = _MESSAGE_OPTION,
    body_line: Optional[List[str]] = _BODY_OPTION,
    parent_ref: str = _PARENT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Materialize one local slice branch."""
    return run_local_prepared_command(
        locals(),
        overrides={'body_line': body_line or []},
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    pathspec = resolve_cli_path(getattr(args, 'pathspec_file', None))
    try:
        result = materialize_slice_branch(
            current_root,
            branch_name=getattr(args, 'branch', ''),
            pathspec_file=pathspec or str(getattr(args, 'pathspec_file', '') or ''),
            message=getattr(args, 'message', ''),
            body_lines=tuple(getattr(args, 'body_line', []) or ()),
            parent_ref=getattr(args, 'parent_ref', 'HEAD'),
        )
    except (RuntimeError, ValueError) as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    emit_line(f'Local slice branch: {result.branch_name}')
    emit_line(f'Slice commit: {result.commit_sha}')
    emit_line(f'Slice tree: {result.tree_sha}')
    emit_line(f'Parent ref: {result.parent_ref}')
    emit_line(f'Pathspec file: {result.pathspec_file.as_posix()}')
    return 0
