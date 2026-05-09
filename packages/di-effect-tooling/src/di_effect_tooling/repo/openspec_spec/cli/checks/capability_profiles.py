"""OpenSpec capability-profile alignment CLI.

Responsibility: expose package-owned validation for tracked OpenSpec capability-local profiles.
Usage: invoke via ``di-effect repo openspec check capability-profiles`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; profile loading and validation live in runtime helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.result.issues import emit_issue_check_outcome
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles import (
    load_openspec_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.validation import (
    validate_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading import (
    read_live_capability_catalog,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.checks.capability_profiles'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_CAPABILITY_PROFILES_REEXEC'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Fail when tracked OpenSpec capability-local profiles drift from live specs.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the OpenSpec capability-profile alignment check."""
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


def _collect_validation_state(root: Path) -> Tuple[List[str], int, int]:
    live_catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    issues = validate_capability_profiles(
        profiles,
        live_capabilities=live_catalog,
        root=root,
    )
    return issues, len(profiles), len(live_catalog)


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
    try:
        issues, profile_count, capability_count = _collect_validation_state(root)
    except (TypeError, ValueError) as exc:
        emit_check_error('OpenSpec capability profiles', reason=str(exc))
        return 2
    return emit_issue_check_outcome(
        'OpenSpec capability profiles',
        rows=[('Profiles', profile_count), ('Live capabilities', capability_count)],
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

main = typer_app_main(app)
