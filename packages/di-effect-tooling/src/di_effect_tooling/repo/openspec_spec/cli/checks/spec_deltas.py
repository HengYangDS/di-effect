"""OpenSpec spec-delta gate CLI.

Responsibility: expose package-owned validation that governed code changes include OpenSpec deltas.
Usage: invoke via ``di-effect repo openspec check spec-deltas`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; changed-surface aggregation lives in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_change.model.findings import render_change_findings
from di_effect_tooling.repo.openspec_change.routing.findings.model import render_routing_findings
from di_effect_tooling.repo.openspec_changed.surface.model.aggregate import (
    OpenSpecChangedSurfaceAggregate,
)
from di_effect_tooling.repo.openspec_changed.surface.reading import (
    read_openspec_changed_surface_aggregate,
)
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.openspec_spec.validation.findings import render_spec_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_SPEC_DELTAS_REEXEC'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Require OpenSpec capability deltas when code changes.', add_completion=False
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the OpenSpec spec-delta gate."""
    return run_local_prepared_command(
        locals(),
        runner=_run,
        post_prepare=lambda args: attach_control_args(
            args,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _gate_issues(surface_aggregate: OpenSpecChangedSurfaceAggregate) -> Tuple[str, ...]:
    return render_spec_findings(surface_aggregate.changed_spec_aggregate.blocking_findings) + (
        render_change_findings(surface_aggregate.changed_change_aggregate.blocking_findings)
    )


def _routing_diagnostics(
    surface_aggregate: OpenSpecChangedSurfaceAggregate,
) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    governance_issues = tuple(
        render_routing_findings(surface_aggregate.routing_surface_aggregate.governance_findings)
    )
    routing_issues = tuple(
        render_routing_findings(surface_aggregate.routing_surface_aggregate.findings)
    )
    return governance_issues, routing_issues


def _render_validation_failure_report(
    surface_aggregate: OpenSpecChangedSurfaceAggregate,
    issues: Tuple[str, ...],
) -> str:
    surface = surface_aggregate.surface
    governance_issues, routing_issues = _routing_diagnostics(surface_aggregate)
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Changed paths', len(surface.normalized_paths)),
                ('Code touched', surface.code_touched),
                ('Spec touched', surface.spec_touched),
                ('Blocking issues', len(issues)),
                ('Routing governance diagnostics', len(governance_issues)),
                ('Routing diagnostics', len(routing_issues)),
            ],
        ),
        render_section('Blocking issues', bullets=issues),
    ]
    if governance_issues:
        sections.append(
            render_section(
                'Supplemental routing governance diagnostics',
                bullets=governance_issues,
            )
        )
    if routing_issues:
        sections.append(
            render_section(
                'Supplemental routing diagnostics',
                bullets=routing_issues,
            )
        )
    sections.append(
        render_section(
            'Hint',
            bullets=[
                'fix blocking OpenSpec findings first; routing diagnostics are supplemental but should be cleared before merge'
            ],
        )
    )
    return render_report('Spec delta', sections)


def _render_missing_delta_report(surface_aggregate: OpenSpecChangedSurfaceAggregate) -> str:
    surface = surface_aggregate.surface
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', 'failed'),
                ('Changed paths', len(surface.normalized_paths)),
                ('Code touched', surface.code_touched),
                ('Spec touched', surface.spec_touched),
                ('Active change directories', len(surface.active_change_dirs)),
            ],
        ),
        render_section(
            'Requirement',
            bullets=['code changes require a tracked OpenSpec delta'],
        ),
        render_section(
            'How to comply',
            bullets=[
                'create openspec/changes/<slug>/proposal.md',
                'create openspec/changes/<slug>/tasks.md',
                'add specs/<capability>/spec.md under the change, or update openspec/specs/<capability>/spec.md',
            ],
        ),
    ]
    return render_report('Spec delta', sections)


def _run(args: object) -> int:
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        build_control_reexec_argv(args),
        root=root,
        reexec_env=_REEXEC_ENV,
    )
    if reexec_exit_code is not None:
        return reexec_exit_code

    changed = git_changed_files(root, base=None, head=None)
    if not changed:
        emit_check_skip('Spec delta', reason='no changed files')
        return 0

    surface_aggregate = read_openspec_changed_surface_aggregate(root, changed)
    surface = surface_aggregate.surface

    if not surface.code_touched:
        emit_check_skip('Spec delta', reason='no code changes')
        return 0

    if surface.spec_touched:
        issues = _gate_issues(surface_aggregate)
        if issues:
            emit_report(
                _render_validation_failure_report(surface_aggregate, issues),
                level='error',
            )
            return 1
        emit_check_success('Spec delta', detail='spec changes cover code changes')
        return 0

    emit_report(_render_missing_delta_report(surface_aggregate), level='error')
    return 1


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
