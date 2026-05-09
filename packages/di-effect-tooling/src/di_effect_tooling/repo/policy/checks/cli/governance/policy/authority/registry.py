"""Validate the policy registry TOML."""

# ruff: noqa: I001

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Any
from typing import Callable
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.cli.reporting.checks.report import emit_check_success
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_sys_path
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate the policy registry TOML.', add_completion=False)


@app.command()
def run(
    ctx: typer.Context,
    path: Optional[str] = typer.Argument(None, help='Optional registry path.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    return run_local_prepared_command(locals(), runner=_run_policy_registry_check)


# ============================================================================
# Private Helpers
# ============================================================================


def _run_policy_registry_check(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    return _run(cli_args.path)


def _bootstrap_paths() -> None:
    apply_sys_path(repo_root())


def _load_policy_registry_loader() -> Callable[[Optional[str]], Any]:
    from di_effect_data.metadata.registry.defaults import load_policy_registry

    return load_policy_registry


def _run(path: Optional[str]) -> int:
    _bootstrap_paths()
    try:
        load_policy_registry = _load_policy_registry_loader()
    except ImportError as exc:
        emit_check_error(
            'Policy registry', reason=f'unable to import policy registry loader: {exc}'
        )
        return 1

    try:
        registry = load_policy_registry(path)
    except (OSError, TypeError, ValueError) as exc:
        location = path or 'default registry'
        emit_check_error(
            'Policy registry',
            reason=f'failed to load {location}: {exc}',
        )
        return 1

    emit_check_success(
        'Policy registry',
        detail=f'version {registry.version}; keys={len(registry.keys)}; profiles={len(registry.profiles)}',
    )
    return 0


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
