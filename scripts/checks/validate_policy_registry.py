"""Validate the policy registry TOML."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Optional

from di_effect_tooling.cli.check_reporting import emit_check_error
from di_effect_tooling.cli.check_reporting import emit_check_success
from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_sys_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Validate the policy registry TOML.', add_completion=False)

# Helpers


@app.command()
def run(
    ctx: typer.Context,
    path: Optional[str] = typer.Argument(None, help='Optional registry path.'),
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(path=path)
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    return _run(args.path)


# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_paths() -> None:
    """Bootstrap paths."""
    apply_sys_path(repo_root())


def _load_policy_registry_loader():
    """Return the policy registry loader callable."""
    from di_effect_data.metadata_registry.loader import load_policy_registry

    return load_policy_registry


def _run(path: Optional[str]) -> int:
    """Run."""
    _bootstrap_paths()
    try:
        load_policy_registry = _load_policy_registry_loader()
    except ImportError as exc:
        emit_check_error(
            'Policy registry', reason='unable to import policy registry loader: {0}'.format(exc)
        )
        return 1

    try:
        registry = load_policy_registry(path)
    except (OSError, TypeError, ValueError) as exc:
        location = path or 'default registry'
        emit_check_error(
            'Policy registry',
            reason='failed to load {0}: {1}'.format(location, exc),
        )
        return 1

    emit_check_success(
        'Policy registry',
        detail='version {0}; keys={1}; profiles={2}'.format(
            registry.version,
            len(registry.keys),
            len(registry.profiles),
        ),
    )
    return 0


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
