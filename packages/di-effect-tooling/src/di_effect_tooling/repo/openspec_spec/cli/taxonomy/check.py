"""OpenSpec taxonomy overview check CLI.

Responsibility: expose package-owned validation for the published OpenSpec taxonomy overview.
Usage: invoke via ``di-effect repo openspec taxonomy check`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; check logic lives in taxonomy runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.reporting.checks.root_issue_check import RootIssueCheck
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.control import (
    collect_taxonomy_overview_issues,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.taxonomy.check'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_TAXONOMY_CHECK_REEXEC'
_SYNC_COMMAND = build_command_plane_tool_text('repo.openspec.taxonomy.sync')
CLI_CHECK = RootIssueCheck(
    'OpenSpec taxonomy overview',
    collect_issues=collect_taxonomy_overview_issues,
    resolve_root=repo_root,
    hint=f'run {_SYNC_COMMAND}',
    success_detail='Published OpenSpec taxonomy overview is synchronized with live capability specs.',
)

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Validate the published OpenSpec taxonomy overview against live capability specs.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the OpenSpec taxonomy overview drift check."""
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
    return CLI_CHECK.run(argv=())


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
