"""Fast-forward a managed target branch from one integration source ref.

Responsibility: expose fast-forward-only branch synchronization as one package-owned CLI surface.
Usage: invoke from the unified `di-effect repo ...` command plane or focused package tests.
Boundary: CLI parsing, status reporting, and delegation to branch-promotion helpers only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.branch_promotion.fast_forward import fast_forward_managed_branch
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Fast-forward a target branch from a source ref.', add_completion=False)

_SOURCE_OPTION = typer.Option(
    None,
    '--source',
    help='Source ref to fast-forward from (default: auto-detect dev/develop branch).',
)

_TARGET_OPTION = typer.Option(
    None,
    '--target',
    help='Target ref to fast-forward (default: remote default branch).',
)

_PUSH_OPTION = typer.Option(True, '--push/--no-push', help='Push target update to remote.')


@app.command()
def run(
    ctx: typer.Context,
    source: Optional[str] = _SOURCE_OPTION,
    target: Optional[str] = _TARGET_OPTION,
    push: bool = _PUSH_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the fast-forward synchronization CLI."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    emit_line('Fetching refs before fast-forward sync...')
    try:
        result = fast_forward_managed_branch(
            current_root,
            source_ref=getattr(args, 'source', None),
            target_ref=getattr(args, 'target', None),
            push=bool(getattr(args, 'push', True)),
        )
    except ValueError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 2
    except RuntimeError as exc:
        emit_line(str(exc), file=sys.stderr)
        return 1
    emit_line(f'Resolved fast-forward sync: {result.source_ref} -> {result.target_ref}')
    if result.already_aligned:
        emit_line('Target already aligned with source; no update needed.')
        return 0
    if not bool(getattr(args, 'push', True)):
        emit_line('Fast-forward validated (push disabled).')
        return 0
    emit_line(f'Fast-forward push complete: {result.source_ref} -> {result.target_branch}.')
    return 0
