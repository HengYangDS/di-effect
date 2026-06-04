"""OpenSpec spec-delta gate CLI.

Responsibility: expose package-owned validation that governed code changes include OpenSpec deltas.
Usage: invoke via ``di-effect repo openspec check spec-deltas`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; changed-surface aggregation lives in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Annotated

from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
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
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.spec_deltas'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_SPEC_DELTAS_REEXEC'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.spec-deltas')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Require OpenSpec capability deltas when code changes.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Run the OpenSpec spec-delta gate."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run(
        attach_control_args(
            args,
            config_path=config_path,
            config_section=config_section,
            log_json=log_json,
        )
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _gate_issues(surface_aggregate: OpenSpecChangedSurfaceAggregate) -> tuple[str, ...]:
    return render_spec_findings(surface_aggregate.changed_spec_aggregate.blocking_findings) + (
        render_change_findings(surface_aggregate.changed_change_aggregate.blocking_findings)
    )


def _routing_diagnostics(
    surface_aggregate: OpenSpecChangedSurfaceAggregate,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    governance_issues = tuple(
        render_routing_findings(surface_aggregate.routing_surface_aggregate.governance_findings)
    )
    routing_issues = tuple(
        render_routing_findings(surface_aggregate.routing_surface_aggregate.findings)
    )
    return governance_issues, routing_issues


def _render_validation_failure_report(
    surface_aggregate: OpenSpecChangedSurfaceAggregate,
    issues: tuple[str, ...],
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
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    reexec_exit_code = maybe_reexec_module_in_host_env(
        _MODULE_NAME,
        build_control_reexec_argv(cli_args),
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

main = cyclopts_app_main(app)
