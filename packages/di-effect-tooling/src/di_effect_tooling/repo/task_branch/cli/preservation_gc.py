"""Task-branch preservation GC CLI.

Responsibility: expose safe duplicate cleanup for off-repo task-branch preservation bundles.
Usage: invoke as ``di-effect repo task-branch preservation-gc``.
Boundary: dry-run by default; apply only removes duplicate task/head preservation entries.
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
from di_effect_tooling.cli.runtime_support.config import resolve_cli_path
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.runtime.process.json_report import write_json_report
from di_effect_tooling.repo.task_branch.preservation import run_preservation_gc

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/preservation_gc.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Inspect or clean duplicate local task-branch preservation bundles.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    preservation_root: Optional[str] = typer.Option(
        None,
        '--preservation-root',
        help='Explicit preservation root override.',
    ),
    output_json_path: str = typer.Option(
        _DEFAULT_OUTPUT_JSON_PATH,
        '--output-json-path',
        help='JSON report path.',
    ),
    apply: bool = typer.Option(
        False,
        '--apply',
        help='Remove duplicate task/head preservation entries. Default is dry-run.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Inspect or clean duplicate task-branch preservation entries."""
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
    result = run_preservation_gc(
        primary_root,
        preservation_root=resolve_cli_path(getattr(args, 'preservation_root', None)),
        apply=bool(getattr(args, 'apply', False)),
    )
    report = write_json_report(
        root=primary_root,
        output_json=str(getattr(args, 'output_json_path', '') or _DEFAULT_OUTPUT_JSON_PATH),
        payload=result.to_dict(),
        status='pass',
        exit_code=0,
    )
    emit_line(
        'Task preservation GC: mode={} present={} batches={} entries={} duplicates={} reclaimable_bytes={} removed_task_dirs={} removed_empty_batches={} report={}'.format(
            'apply' if result.apply else 'dry-run',
            str(bool(result.present)).lower(),
            int(result.batch_count),
            int(result.task_entry_count),
            int(result.duplicate_task_entry_count),
            int(result.reclaimable_duplicate_bytes),
            len(result.removed_task_dirs),
            len(result.removed_empty_batches),
            report.output_path,
        )
    )
    if result.planned_removals and not result.apply:
        emit_line('Dry-run only; re-run with --apply to remove duplicate preservation entries.')
    return 0
