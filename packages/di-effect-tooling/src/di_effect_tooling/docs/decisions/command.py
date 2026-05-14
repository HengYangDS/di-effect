"""ADR and DEC decision-record authoring commands.

Responsibility: expose mutating decision-record authoring workflows.
Usage: invoke via
``di-effect docs decision create|update|supersede|archive|refresh|check|report|trace``.
Boundary: CLI option binding only; update mechanics live in the decision runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

import di_effect_tooling.docs.decisions.lifecycle.authoring as decision_authoring_runtime
import di_effect_tooling.docs.decisions.lifecycle.create as decision_create_runtime
import di_effect_tooling.docs.decisions.lifecycle.reporting as decision_reporting_runtime
import di_effect_tooling.docs.decisions.lifecycle.update as decision_update_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as decision_artifacts_runtime
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Types and Constants
# ============================================================================

decision_create_command = RuntimeNamespace(run=decision_create_runtime.run)
decision_update_command = RuntimeNamespace(run=decision_update_runtime.run)
decision_refresh_command = RuntimeNamespace(run=decision_artifacts_runtime.run)
decision_supersede_command = RuntimeNamespace(run=decision_authoring_runtime.run_supersede)
decision_archive_command = RuntimeNamespace(run=decision_authoring_runtime.run_archive)
decision_check_command = RuntimeNamespace(run=decision_authoring_runtime.run_check)
decision_report_command = RuntimeNamespace(run=decision_reporting_runtime.run_report)
decision_trace_command = RuntimeNamespace(run=decision_reporting_runtime.run_trace)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Manage ADR and DEC decision records.', add_completion=False)

_DECISION_RECORD_ID_ARGUMENT = typer.Argument(
    ...,
    help='Decision record id such as ADR-041 or DEC-011.',
)

_DECISION_KIND_ARGUMENT = typer.Argument(
    ...,
    help='Decision record kind: ADR or DEC.',
)


@app.callback()
def _main(_ctx: typer.Context) -> None:
    return None


@app.command(name='update')
def _update(  # noqa: PLR0913
    ctx: typer.Context,
    record_id: str = _DECISION_RECORD_ID_ARGUMENT,
    from_version: Optional[str] = typer.Option(
        None,
        '--from-version',
        help='Current Decision Version expected by the caller.',
    ),
    version: Optional[str] = typer.Option(None, '--version', help='Decision Version value.'),
    change_date: Optional[str] = typer.Option(
        None,
        '--change-date',
        help='Decision Change Date value.',
    ),
    review_date: Optional[str] = typer.Option(
        None,
        '--review-date',
        help='Record Review Date value.',
    ),
    change_class: Optional[str] = typer.Option(
        None,
        '--change-class',
        help='Decision Change Ledger class.',
    ),
    authority_delta: Optional[str] = typer.Option(
        None,
        '--authority-delta',
        help='Latest ledger authority delta text.',
    ),
    evidence: Optional[str] = typer.Option(
        None,
        '--evidence',
        help='Latest ledger evidence text.',
    ),
    refresh_derived: bool = typer.Option(
        True,
        '--refresh-derived/--no-refresh-derived',
        help='Refresh generated decision artifacts after updating the record.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Validate and preview without editing records or refreshing generated artifacts.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_update_command.run)


@app.command(name='create')
def _create(  # noqa: PLR0913
    ctx: typer.Context,
    kind: str = _DECISION_KIND_ARGUMENT,
    title: Optional[str] = typer.Option(None, '--title', help='Decision title.'),
    slug: Optional[str] = typer.Option(None, '--slug', help='Filename slug.'),
    record_id: Optional[str] = typer.Option(
        None,
        '--record-id',
        help='Explicit record id such as ADR-042; omitted means next available id.',
    ),
    decision_date: Optional[str] = typer.Option(
        None,
        '--decision-date',
        help='Initial Decision Date in YYYY-MM-DD form.',
    ),
    review_date: Optional[str] = typer.Option(
        None,
        '--review-date',
        help='Initial Record Review Date in YYYY-MM-DD form.',
    ),
    owner: str = typer.Option(
        'architecture-committee',
        '--owner',
        help='Frontmatter owner.',
    ),
    summary: Optional[str] = typer.Option(None, '--summary', help='Frontmatter summary.'),
    scope: Optional[str] = typer.Option(None, '--scope', help='Body Scope metadata value.'),
    decision_makers: str = typer.Option(
        'Architecture Committee | Repository Steward',
        '--decision-makers',
        help='Decision Makers metadata value.',
    ),
    priority: str = typer.Option('P1', '--priority', help='ADR Priority metadata value.'),
    authority_delta: Optional[str] = typer.Option(
        None,
        '--authority-delta',
        help='Initial ledger authority delta.',
    ),
    refresh_derived: bool = typer.Option(
        True,
        '--refresh-derived/--no-refresh-derived',
        help='Refresh generated decision artifacts after creating the record.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Validate and preview without writing records or refreshing generated artifacts.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_create_command.run)


@app.command(name='supersede')
def _supersede(  # noqa: PLR0913
    ctx: typer.Context,
    record_id: str = _DECISION_RECORD_ID_ARGUMENT,
    superseded_by: str = typer.Argument(
        ...,
        help='Accepted same-family replacement record id such as ADR-042 or DEC-012.',
    ),
    from_version: Optional[str] = typer.Option(
        None,
        '--from-version',
        help='Current Decision Version expected by the caller.',
    ),
    version: Optional[str] = typer.Option(
        None, '--version', help='Superseded record next version.'
    ),
    change_date: Optional[str] = typer.Option(
        None,
        '--change-date',
        help='Decision Change Date for the supersession event.',
    ),
    review_date: Optional[str] = typer.Option(
        None,
        '--review-date',
        help='Record Review Date for the supersession event.',
    ),
    authority_delta: Optional[str] = typer.Option(
        None,
        '--authority-delta',
        help='Latest ledger authority delta text.',
    ),
    evidence: Optional[str] = typer.Option(
        None,
        '--evidence',
        help='Latest ledger evidence text.',
    ),
    refresh_derived: bool = typer.Option(
        True,
        '--refresh-derived/--no-refresh-derived',
        help='Refresh generated decision artifacts after superseding the record.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Validate and preview without editing records or refreshing generated artifacts.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_supersede_command.run)


@app.command(name='archive')
def _archive(
    ctx: typer.Context,
    record_id: str = _DECISION_RECORD_ID_ARGUMENT,
    refresh_derived: bool = typer.Option(
        True,
        '--refresh-derived/--no-refresh-derived',
        help='Refresh generated decision artifacts after archiving the record.',
    ),
    dry_run: bool = typer.Option(
        False,
        '--dry-run',
        help='Validate and preview without moving the record.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_archive_command.run)


@app.command(name='refresh')
def _refresh(
    ctx: typer.Context,
    update_derived: bool = typer.Option(
        True,
        '--refresh-derived/--check',
        help='Refresh generated ADR/DEC indexes and dependency maps, or only check them.',
    ),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_refresh_command.run)


@app.command(name='check')
def _check(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_check_command.run)


@app.command(name='report')
def _report(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_report_command.run)


@app.command(name='trace')
def _trace(
    ctx: typer.Context,
    record: Optional[str] = typer.Option(
        None,
        '--record',
        help='Filter to graph edges whose source or target is a decision id such as ADR-041.',
    ),
    package: Optional[str] = typer.Option(
        None,
        '--package',
        help='Filter to implementation targets in a package bucket such as packages/di-effect-core.',
    ),
    surface: Optional[str] = typer.Option(
        None,
        '--surface',
        help='Filter to a process-surface lens bucket such as OpenSpec lifecycle.',
    ),
    edge_type: Optional[str] = typer.Option(
        None,
        '--edge-type',
        help='Filter to a graph edge type such as implementation, spec, evidence, or registry.',
    ),
    target_contains: Optional[str] = typer.Option(
        None,
        '--target-contains',
        help='Filter to graph edges whose target contains this substring.',
    ),
    limit: int = typer.Option(100, '--limit', help='Maximum matching edges to display.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    return run_prepared_command(locals(), runner=decision_trace_command.run)


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
