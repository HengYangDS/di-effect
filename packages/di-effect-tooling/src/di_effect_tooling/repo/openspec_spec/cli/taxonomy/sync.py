"""OpenSpec taxonomy overview sync CLI.

Responsibility: expose package-owned regeneration for the published OpenSpec taxonomy overview.
Usage: invoke via ``di-effect repo openspec taxonomy sync`` or focused package CLI tests.
Boundary: CLI option binding and host-env delegation only; update logic lives in taxonomy runtime.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.host_env.runtime.reexec import maybe_reexec_module_in_host_env
from di_effect_tooling.repo.openspec_spec.cli._control import attach_control_args
from di_effect_tooling.repo.openspec_spec.cli._control import build_control_reexec_argv
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.control import sync_taxonomy_overview
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.rendering import (
    OPENSPEC_TAXONOMY_README_PATH,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_MODULE_NAME = 'di_effect_tooling.repo.openspec_spec.cli.taxonomy.sync'
_REEXEC_ENV = 'DI_EFFECT_REPO_OPENSPEC_TAXONOMY_SYNC_REEXEC'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Regenerate the published OpenSpec taxonomy overview from live capability specs.',
    add_completion=False,
)


@app.command()
def run(
    ctx: typer.Context,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Sync the published OpenSpec taxonomy overview."""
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
    try:
        changed = sync_taxonomy_overview(root)
    except (OSError, ValueError) as exc:
        emit_line(str(exc))
        return 1

    if not changed:
        emit_line('OpenSpec taxonomy overview is already up to date.')
        return 0

    emit_line(f'Updated OpenSpec taxonomy overview: {OPENSPEC_TAXONOMY_README_PATH.as_posix()}')
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
