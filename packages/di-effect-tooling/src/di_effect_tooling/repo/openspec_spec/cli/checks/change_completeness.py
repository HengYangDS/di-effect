"""OpenSpec active-change completeness CLI.

Responsibility: expose package-owned validation for active OpenSpec change completeness and routing consistency.
Usage: invoke via ``di-effect repo openspec check change-completeness`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; surface aggregation and routing findings live in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.report import emit_check_skip
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report
from di_effect_tooling.cli.reporting.presentation import render_section
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_change.model.snapshot import REQUIRED_ACTIVE_CHANGE_ARTIFACTS
from di_effect_tooling.repo.openspec_change.routing.findings.projection import (
    routing_workspace_governance_findings_for_entries,
)
from di_effect_tooling.repo.openspec_change.surface.aggregate import (
    read_active_change_surface_aggregates,
)
from di_effect_tooling.repo.openspec_change.surface.workspace_consistency import (
    read_openspec_workspace_consistency,
)
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_ARTIFACTS = REQUIRED_ACTIVE_CHANGE_ARTIFACTS
_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.change_completeness'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_CHANGE_COMPLETENESS_REEXEC'
_MAX_PENDING_LIFECYCLE_PATHS_IN_REPORT = 20
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.change-completeness')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Enforce OpenSpec active change completeness and proposal-capability consistency.',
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
    """Run the OpenSpec change-completeness check."""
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


def _guidance_text() -> str:
    return (
        'Each active change folder must contain at least: '
        + ', '.join(REQUIRED_ARTIFACTS)
        + ', one delta spec under specs/<capability>/spec.md, a valid proposal capability contract, '
        'required `subject=` / `reuse=` capability metadata, optional dynamic facet metadata that matches the tracked registry, and a synchronized tasks.md status block. '
        'Changes that introduce new capabilities or declare `reuse=extract` must include `design.md`. '
        'One active subject must not be split across multiple capability owners, and the same active subject must not appear in multiple active changes at once. '
        'A change slug must not exist in both active and archived lifecycle roots at the same time.'
    )


def _pluralize(count: int, *, singular: str, plural: str) -> str:
    label = singular if count == 1 else plural
    return f'{count} {label}'


def _pending_lifecycle_paths_summary(paths: Sequence[str]) -> str:
    shown = tuple(paths[:_MAX_PENDING_LIFECYCLE_PATHS_IN_REPORT])
    rendered = ', '.join(f'`{path}`' for path in shown)
    remaining = len(paths) - len(shown)
    if remaining <= 0:
        return f'Pending paths: {rendered}.'
    return (
        f'Pending paths (showing {len(shown)} of {len(paths)}): {rendered}, ... '
        f'(+{remaining} more; run '
        '`git status --short openspec/changes` for the full lifecycle path list).'
    )


def _render_report(
    *,
    status: str,
    active_changes: int,
    errors: Sequence[str] = (),
    warnings: Sequence[str] = (),
) -> str:
    sections = [
        render_section(
            'Summary',
            rows=[
                ('Status', status),
                ('Active changes', active_changes),
                ('Errors', len(errors)),
                ('Warnings', len(warnings)),
            ],
        )
    ]
    if errors:
        sections.append(render_section('Errors', bullets=errors))
    if warnings:
        sections.append(render_section('Warnings', bullets=warnings))
    if errors:
        sections.append(render_section('Guidance', body=[_guidance_text()]))
    return render_report('OpenSpec Change Completeness', sections)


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

    workspace_consistency = read_openspec_workspace_consistency(root)
    aggregates = read_active_change_surface_aggregates(root)

    if not aggregates and not workspace_consistency.has_pending_lifecycle_mutations:
        emit_check_skip('OpenSpec change completeness', reason='no active change folders found')
        return 0

    all_errors: list[str] = []
    all_warnings: list[str] = []
    all_routing_entries = []

    for aggregate in aggregates:
        all_errors.extend(aggregate.errors)
        all_warnings.extend(aggregate.warnings)
        all_routing_entries.extend(aggregate.routing_entries)

    for finding in routing_workspace_governance_findings_for_entries(tuple(all_routing_entries)):
        if finding.is_blocking:
            all_errors.append(finding.text)
            continue
        all_warnings.append(finding.text)

    for overlap in workspace_consistency.duplicate_lifecycle_slugs:
        all_errors.append(
            f'OpenSpec workspace consistency: change slug `{overlap.slug}` exists in both lifecycle locations: '
            f'`{overlap.active_path}` and `{overlap.archived_path}`.'
        )

    if workspace_consistency.is_post_archive_closeout_pending:
        all_warnings.append(
            'OpenSpec workspace consistency: no active change folders remain, but pending '
            'lifecycle mutations indicate a post-archive workspace before commit. Official '
            '`openspec list` is expected to be empty until the closeout commit lands. '
            + _pending_lifecycle_paths_summary(workspace_consistency.pending_lifecycle_paths)
        )

    if all_errors:
        emit_report(
            _render_report(
                status='failed',
                active_changes=len(aggregates),
                errors=all_errors,
                warnings=all_warnings,
            ),
            level='error',
        )
        return 1

    if all_warnings:
        emit_report(
            _render_report(
                status='warning',
                active_changes=len(aggregates),
                warnings=all_warnings,
            )
        )
        emit_check_success(
            'OpenSpec change completeness',
            detail='validated {} active change folder(s) with {}'.format(
                len(aggregates),
                _pluralize(len(all_warnings), singular='advisory', plural='advisories'),
            ),
        )
        return 0

    emit_check_success(
        'OpenSpec change completeness',
        detail=f'validated {len(aggregates)} active change folder(s)',
    )
    return 0


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
