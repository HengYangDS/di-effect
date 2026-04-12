"""Run Bandit security checks with repo defaults."""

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
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.paths import BANDIT_CONFIG
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import resolve_config_path
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / BANDIT_CONFIG
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'security' / 'bandit.json'
DEFAULT_TARGETS = [
    SCRIPT_ROOT / 'packages',
]

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run Bandit security checks with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--bandit-config',
    help='Bandit config path.',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    help='Output report path (format controlled by --format).',
)
_FORMAT_OPTION = typer.Option(
    'json',
    '--format',
    '-f',
    help='Bandit output format.',
)
_TARGETS_ARG = typer.Argument(
    None,
    help='Targets to scan (defaults to packages/ only).',
)


@app.command()
def run(
    ctx: typer.Context,
    targets: Optional[List[Path]] = _TARGETS_ARG,
    config: Path = _CONFIG_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    format: str = _FORMAT_OPTION,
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
        targets=targets,
        config=config,
        output=output,
        format=format,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    config_file = resolve_config_path(args.config, root=SCRIPT_ROOT)
    if not config_file:
        return 1

    command = require_executable('bandit', install_hint='Install bandit first.')
    if not command:
        return 1

    target_paths = args.targets or DEFAULT_TARGETS
    target_paths = [Path(path).resolve() for path in target_paths]

    output_path = ensure_output_file(args.output) if args.output else None

    args_list = [command, '-c', str(config_file), '-r', *[str(path) for path in target_paths]]
    if args.format:
        args_list.extend(['-f', args.format])
    if output_path:
        args_list.extend(['-o', str(output_path)])

    env = apply_pythonpath()
    exit_code = run_labeled_command('Running Bandit', args_list, cwd=SCRIPT_ROOT, env=env)

    if output_path:
        emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')

    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
