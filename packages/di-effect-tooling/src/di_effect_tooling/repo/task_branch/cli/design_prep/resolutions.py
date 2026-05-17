"""Design-prep resolution ledger CLI.

Responsibility: expose tracked per-path resolution decisions for retained design-prep queues.
Usage: invoke as ``di-effect repo task-branch design-prep-resolutions``.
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
from di_effect_tooling.repo.task_branch.design_prep.resolutions import (
    build_design_prep_resolution_ledger,
)

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_OUTPUT_JSON_PATH = 'var/artifacts/coordination/design_prep_resolutions.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Build a read-only design-prep resolution ledger report.',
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
    policy_path: Optional[str] = typer.Option(
        None,
        '--policy-path',
        help='Explicit design-prep resolutions policy path.',
    ),
    output_json_path: str = typer.Option(
        _DEFAULT_OUTPUT_JSON_PATH,
        '--output-json-path',
        help='JSON report path.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Build a read-only design-prep resolution ledger."""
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
    payload = build_design_prep_resolution_ledger(
        primary_root,
        design_prep_root=resolve_cli_path(getattr(args, 'design_prep_root', None)),
        policy_path=resolve_cli_path(getattr(args, 'policy_path', None)),
    )
    report = write_json_report(
        root=primary_root,
        output_json=str(getattr(args, 'output_json_path', '') or _DEFAULT_OUTPUT_JSON_PATH),
        payload=payload,
        status='fail' if _int_token(payload.get('error_count')) else 'pass',
        exit_code=1 if _int_token(payload.get('error_count')) else 0,
    )
    emit_line(
        'Design-prep resolutions: configured={} applied={} stale={} errors={} decisions={} report={}'.format(
            _int_token(payload.get('resolution_count')),
            _int_token(payload.get('applied_resolution_count')),
            _int_token(payload.get('stale_resolution_count')),
            _int_token(payload.get('error_count')),
            _compact_counts(_mapping(payload.get('decision_counts'))),
            report.output_path,
        )
    )
    return 1 if _int_token(payload.get('error_count')) else 0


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
