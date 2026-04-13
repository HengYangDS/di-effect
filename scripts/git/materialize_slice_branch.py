#!/usr/bin/env python
"""Materialize one local integration branch from a pathspec-defined slice.

Responsibility: Build one local proof branch from a temporary git index without touching the live index.
Usage: Run via `python -m scripts.git.materialize_slice_branch integration/<name> --pathspec-file <file> --message <subject>`.
Boundary: Creates or refreshes only local `integration/*` refs.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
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
from di_effect_tooling.repo.slice_branch_materialization import materialize_slice_branch

# ============================================================================
# Types and Constants
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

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
    args = prepare_cli_args(
        ctx,
        branch=branch,
        pathspec_file=pathspec_file,
        message=message,
        body_line=body_line or [],
        parent_ref=parent_ref,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args, current_root=repo_root())


# ============================================================================
# Helpers
# ============================================================================


def _run(args, *, current_root: Path) -> int:
    """Run one local slice-branch materialization cycle."""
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
    emit_line('Local slice branch: {0}'.format(result.branch_name))
    emit_line('Slice commit: {0}'.format(result.commit_sha))
    emit_line('Slice tree: {0}'.format(result.tree_sha))
    emit_line('Parent ref: {0}'.format(result.parent_ref))
    emit_line('Pathspec file: {0}'.format(result.pathspec_file.as_posix()))
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
