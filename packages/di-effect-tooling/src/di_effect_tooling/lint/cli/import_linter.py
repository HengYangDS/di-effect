"""Import Linter package-owned CLI runtime.

Responsibility: expose the canonical Import Linter CLI surface and execute the repo-standard
command.
Usage: invoke from root command-plane bindings, stable script projections, or package workflows.
Boundary: CLI/reporting plus subprocess execution only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.cli.runtime_support.cache import cache_option
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.lint.paths.python import IMPORT_LINTER_CONFIG
from di_effect_tooling.process.commands.discovery import require_executable
from di_effect_tooling.process.commands.discovery import resolve_config_path
from di_effect_tooling.repo.paths.resolution import resolve_repo_path
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_CONFIG = Path(IMPORT_LINTER_CONFIG)
DEFAULT_CACHE_DIR = Path('var/cache/import-linter')
_RUN_LABEL = 'Running Import Linter'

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

_CACHE_OPTION = cache_option('Enable Import Linter cache.', default=True)


@app.command('run')
def run_command(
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
    return run_local_prepared_command(
        locals(),
        runner=run,
    )


# ============================================================================
# Public API
# ============================================================================


def build_import_linter_command(
    executable: str,
    *,
    config_file: Path,
    cache: bool,
    cache_dir: Path,
    contracts: List[str],
) -> List[str]:
    """Build the canonical Import Linter argv."""
    command = [executable, '--config', str(config_file)]
    if cache:
        cache_root = cache_dir.resolve()
        cache_root.mkdir(parents=True, exist_ok=True)
        command.extend(['--cache-dir', str(cache_root)])
    else:
        command.append('--no-cache')
    for name in contracts:
        command.extend(['--contract', name])
    return command


def run(args: DynamicValue) -> int:
    """Execute Import Linter with repo-standard defaults."""
    root = repo_root()
    config_path = resolve_repo_path(root, str(args.config))
    config_file = resolve_config_path(config_path, root=root)
    if not config_file:
        return 1

    executable = require_executable(
        'lint-imports',
        install_hint='Install import-linter first.',
    )
    if not executable:
        return 1

    command = build_import_linter_command(
        executable,
        config_file=config_file,
        cache=bool(args.cache),
        cache_dir=resolve_repo_path(root, str(args.cache_dir)),
        contracts=[str(item) for item in (args.contract or [])],
    )
    return run_labeled_command(
        _RUN_LABEL,
        command,
        cwd=root,
        env=apply_pythonpath(),
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
