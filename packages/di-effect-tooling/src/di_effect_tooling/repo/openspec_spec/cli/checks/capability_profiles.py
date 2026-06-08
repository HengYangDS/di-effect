"""OpenSpec capability-profile alignment CLI.

Responsibility: expose package-owned validation for tracked OpenSpec capability-local profiles.
Usage: invoke via ``di-effect repo openspec check capability-profiles`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; profile loading and validation live in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Annotated

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.coverage_matrix import (
    build_capability_facet_coverage_matrix,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.coverage_matrix import (
    count_capability_facet_coverage_gaps,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles import (
    load_openspec_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.validation import (
    validate_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_coverage_policy,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading import (
    read_live_capability_catalog,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.capability_profiles'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_CAPABILITY_PROFILES_REEXEC'
PUBLIC_COMMAND = build_command_plane_tool_text('repo.openspec.check.capability-profiles')
_EXPLICIT_OPTIONS: dict[str, tuple[str, ...]] = {}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Fail when tracked OpenSpec capability-local profiles drift from live specs.',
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
            help='TOML table path for config defaults.',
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
    """Run the OpenSpec capability-profile alignment check."""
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


def _collect_validation_state(root: Path) -> tuple[list[str], int, int, int, int]:
    live_catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    coverage_policy = load_dynamic_facet_coverage_policy()
    coverage_matrix = build_capability_facet_coverage_matrix(
        profiles,
        required_coverage_axes=coverage_policy.required_axes,
        authority_axis_groups=coverage_policy.authority_axis_groups,
    )
    issues = validate_capability_profiles(
        profiles,
        live_capabilities=live_catalog,
        required_coverage_axes=coverage_policy.required_axes,
        authority_axis_groups=coverage_policy.authority_axis_groups,
        root=root,
    )
    return (
        issues,
        len(profiles),
        len(live_catalog),
        len(coverage_matrix),
        count_capability_facet_coverage_gaps(coverage_matrix),
    )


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
    try:
        issues, profile_count, capability_count, coverage_row_count, coverage_gap_count = (
            _collect_validation_state(root)
        )
    except (TypeError, ValueError) as exc:
        emit_check_error('OpenSpec capability profiles', reason=str(exc))
        return 2
    return emit_issue_check_outcome(
        'OpenSpec capability profiles',
        rows=[
            ('Profiles', profile_count),
            ('Live capabilities', capability_count),
            ('Facet coverage rows', coverage_row_count),
            ('Facet coverage gaps', coverage_gap_count),
        ],
        issues=issues,
        hint=(
            'update capability.toml files and family metadata so tracked profiles align with '
            'the live capability catalog'
        ),
        issue_title='Alignment issues',
        success_detail='all tracked profiles align with the live capability catalog',
    )


# ============================================================================
# Main
# ============================================================================

main = cyclopts_app_main(app)
