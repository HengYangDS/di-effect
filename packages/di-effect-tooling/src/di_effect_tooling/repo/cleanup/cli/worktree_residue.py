"""Worktree-residue cleanup CLI.

Responsibility: expose conservative sibling worktree-residue cleanup.
Usage: invoke as ``di-effect repo cleanup worktree-residue``.
Boundary: CLI parsing, report writing, and summary rendering only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.cleanup.worktree_residue import run_worktree_residue_cleanup
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/worktree_residue_cleanup.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Inspect or clean conservative local worktree residue.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    output_json_path: str = typer.Option(
        _DEFAULT_OUTPUT_JSON_PATH,
        '--output-json-path',
        help='JSON report path.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Remove safe empty non-Git sibling residue. Default is dry-run.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Inspect or clean conservative local worktree residue."""
    return run_local_prepared_command(
        locals(),
        runner_kwargs={'current_root': repo_root()},
        runner=_run,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object, *, current_root: Path) -> int:
    primary_root = resolve_primary_checkout_root(current_root)
    result = run_worktree_residue_cleanup(
        primary_root,
        apply=bool(getattr(args, 'apply', False)),
    )
    report = write_json_report(
        root=primary_root,
        output_json=str(getattr(args, 'output_json_path', '') or _DEFAULT_OUTPUT_JSON_PATH),
        payload=result.to_dict(),
        status='pass' if result.exit_code == 0 else 'blocked',
        exit_code=result.exit_code,
    )
    emit_line(
        'Worktree residue cleanup: mode={} entries={} protected={} review={} safe_to_delete={} removed={} failures={} report={}'.format(
            'apply' if result.apply else 'dry-run',
            len(result.entries),
            int(result.protected_count),
            int(result.review_count),
            int(result.safe_to_delete_count),
            len(result.removed_paths),
            len(result.failed_removals),
            report.output_path,
        )
    )
    if result.safe_to_delete_count and not result.apply:
        emit_line('Dry-run only; re-run with --apply to remove safe empty residue.')
    return result.exit_code
