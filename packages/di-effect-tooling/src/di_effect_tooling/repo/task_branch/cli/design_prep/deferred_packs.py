"""Design-prep deferred post-LTS pack ledger CLI.

Responsibility: expose retained deferred design-prep material as bounded future packs.
Usage: invoke as ``di-effect repo task-branch design-prep-deferred-packs``.
Boundary: CLI parsing, report writing, and summary rendering only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
from di_effect_tooling.repo.task_branch.design_prep.deferred_packs import (
    DESIGN_PREP_DEFERRED_PACK_REPORT_REF,
)
from di_effect_tooling.repo.task_branch.design_prep.deferred_packs import (
    build_design_prep_deferred_pack_ledger,
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Build a deferred post-LTS pack ledger for retained design-prep material.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    design_prep_root: str | None = typer.Option(
        None,
        '--design-prep-root',
        help='Explicit design-prep worktree root override.',
    ),
    resolution_policy_path: str | None = typer.Option(
        None,
        '--resolution-policy-path',
        help='Explicit design-prep resolutions policy path.',
    ),
    output_json_path: str = typer.Option(
        DESIGN_PREP_DEFERRED_PACK_REPORT_REF,
        '--output-json-path',
        help='JSON report path.',
    ),
    max_paths_per_pack: int = typer.Option(
        8,
        '--max-paths-per-pack',
        help='Maximum path preview count per pack; negative keeps all paths.',
    ),
    config_path: str | None = CONFIG_OPTION,
    config_section: str | None = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build a bounded deferred design-prep pack ledger."""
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
    payload = build_design_prep_deferred_pack_ledger(
        primary_root,
        design_prep_root=resolve_cli_path(getattr(args, 'design_prep_root', None)),
        resolution_policy_path=resolve_cli_path(getattr(args, 'resolution_policy_path', None)),
        max_paths_per_pack=int(getattr(args, 'max_paths_per_pack', 8)),
    )
    report = write_json_report(
        root=primary_root,
        output_json=str(
            getattr(args, 'output_json_path', '') or DESIGN_PREP_DEFERRED_PACK_REPORT_REF
        ),
        payload=payload,
        status='pass',
        exit_code=0,
    )
    emit_line(
        (
            'Design-prep deferred packs: packs={} entries={} current_lts_actionable={} '
            'next={} report={}'
        ).format(
            _int_token(payload.get('pack_count')),
            _int_token(payload.get('entry_count')),
            _int_token(payload.get('current_lts_actionable_count')),
            payload.get('recommended_pack_id') or '-',
            report.output_path,
        )
    )
    return 0


def _int_token(value: object) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
