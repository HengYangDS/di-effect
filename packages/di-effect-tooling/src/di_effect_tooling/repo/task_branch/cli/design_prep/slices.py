"""Design-prep terminal slice queue CLI.

Responsibility: expose bounded future-work slices from the retained design-prep terminal account.
Usage: invoke as ``di-effect repo task-branch design-prep-slices``.
Boundary: CLI parsing, report writing, and summary rendering only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import cast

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
from di_effect_tooling.repo.task_branch.design_prep.slices import (
    build_design_prep_terminal_slice_queue,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/design_prep_terminal_slices.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Build a bounded slice queue for the retained design-prep terminal account.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    design_prep_root: Optional[str] = typer.Option(
        None,
        '--design-prep-root',
        help='Explicit design-prep worktree root override.',
    ),
    resolution_policy_path: Optional[str] = typer.Option(
        None,
        '--resolution-policy-path',
        help='Explicit design-prep resolutions policy path.',
    ),
    output_json_path: str = typer.Option(
        _DEFAULT_OUTPUT_JSON_PATH,
        '--output-json-path',
        help='JSON report path.',
    ),
    disposition: str = typer.Option(
        '',
        '--disposition',
        help='Filter to one terminal disposition.',
    ),
    top_level: str = typer.Option(
        '',
        '--top-level',
        help='Filter to one top-level path bucket.',
    ),
    include_closed: bool = typer.Option(
        False,
        '--include-closed',
        help='Include closed absorbed/rejected dispositions in the report.',
    ),
    max_paths_per_slice: int = typer.Option(
        12,
        '--max-paths-per-slice',
        help='Maximum path preview count per slice; negative keeps all paths.',
    ),
    max_slices: int = typer.Option(
        80,
        '--max-slices',
        help='Maximum slice rows to include in the report; negative keeps all rows.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build a bounded design-prep terminal slice queue."""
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
    payload = build_design_prep_terminal_slice_queue(
        primary_root,
        design_prep_root=resolve_cli_path(getattr(args, 'design_prep_root', None)),
        resolution_policy_path=resolve_cli_path(getattr(args, 'resolution_policy_path', None)),
        disposition=str(getattr(args, 'disposition', '') or ''),
        top_level=str(getattr(args, 'top_level', '') or ''),
        include_closed=bool(getattr(args, 'include_closed', False)),
        max_paths_per_slice=int(getattr(args, 'max_paths_per_slice', 12)),
        max_slices=int(getattr(args, 'max_slices', 80)),
    )
    report = write_json_report(
        root=primary_root,
        output_json=str(getattr(args, 'output_json_path', '') or _DEFAULT_OUTPUT_JSON_PATH),
        payload=payload,
        status='pass',
        exit_code=0,
    )
    emit_line(
        'Design-prep slices: entries={} slices={} visible={} omitted={} actionable={} dispositions={} report={}'.format(
            _int_token(payload.get('entry_count')),
            _int_token(payload.get('slice_count')),
            _int_token(payload.get('visible_slice_count')),
            _int_token(payload.get('omitted_slice_count')),
            _int_token(payload.get('current_lts_actionable_count')),
            _compact_counts(_mapping(payload.get('disposition_counts'))),
            report.output_path,
        )
    )
    return 0


def _compact_counts(value: Mapping[str, object]) -> str:
    if not value:
        return '-'
    return ','.join('{}:{}'.format(key, value[key]) for key in sorted(value))


def _mapping(value: object) -> Mapping[str, object]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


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
    if isinstance(value, bytes):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0
