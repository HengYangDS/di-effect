"""Run Import Linter with repo-standard configuration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import prepare_cli_args
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.paths import IMPORT_LINTER_CONFIG
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import resolve_config_path
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / IMPORT_LINTER_CONFIG
DEFAULT_CACHE_DIR = SCRIPT_ROOT / 'var' / 'cache' / 'import-linter'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Import Linter with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--import-linter-config',
    help='Import Linter config path.',
)
_CONTRACT_OPTION = typer.Option(
    None,
    '--contract',
    help='Limit to specific contract(s).',
)
_CACHE_DIR_OPTION = typer.Option(
    DEFAULT_CACHE_DIR,
    '--cache-dir',
    help='Cache directory for Import Linter.',
)
_CACHE_OPTION = typer.Option(
    True,
    '--cache/--no-cache',
    help='Enable Import Linter cache.',
)


@app.command()
def run(
    ctx: typer.Context,
    config: Path = _CONFIG_OPTION,
    contract: Optional[List[str]] = _CONTRACT_OPTION,
    cache_dir: Path = _CACHE_DIR_OPTION,
    cache: bool = _CACHE_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = prepare_cli_args(
        ctx,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
        config=config,
        contract=contract,
        cache_dir=cache_dir,
        cache=cache,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    config_file = resolve_config_path(args.config, root=SCRIPT_ROOT)
    if not config_file:
        return 1

    command = require_executable(
        'lint-imports',
        install_hint='Install import-linter first.',
    )
    if not command:
        return 1

    env = apply_pythonpath()
    args_list = [command, '--config', str(config_file)]
    if args.cache:
        cache_root = Path(args.cache_dir).resolve()
        cache_root.mkdir(parents=True, exist_ok=True)
        args_list.extend(['--cache-dir', str(cache_root)])
    else:
        args_list.append('--no-cache')
    if args.contract:
        for name in args.contract:
            args_list.extend(['--contract', name])

    return run_labeled_command('Running Import Linter', args_list, cwd=SCRIPT_ROOT, env=env)


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
