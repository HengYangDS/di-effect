"""Run pydeps for module dependency graphs."""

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
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.repo.pythonpath import apply_pythonpath
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_DOT_OUTPUT = SCRIPT_ROOT / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'pydeps.dot'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run pydeps with repo defaults.', add_completion=False)

_TARGETS_ARG = typer.Argument(
    ...,
    help='Modules or paths to analyze.',
)
_DOT_OUTPUT_OPTION = typer.Option(
    DEFAULT_DOT_OUTPUT,
    '--dot-output',
    help='Dot output path.',
)
_NO_OUTPUT_OPTION = typer.Option(
    True,
    '--no-output/--render',
    help='Disable rendered output files.',
)
_NO_SHOW_OPTION = typer.Option(
    True,
    '--no-show/--show',
    help='Disable viewer launch.',
)
_PYLIB_OPTION = typer.Option(
    False,
    '--pylib',
    help='Include stdlib modules in the graph.',
)
_MAX_BACON_OPTION = typer.Option(
    None,
    '--max-bacon',
    help='Limit dependency depth (Bacon number).',
)
_MAX_MODULE_DEPTH_OPTION = typer.Option(
    None,
    '--max-module-depth',
    help='Limit module depth in the graph.',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    targets: List[str] = _TARGETS_ARG,
    dot_output: Path = _DOT_OUTPUT_OPTION,
    no_output: bool = _NO_OUTPUT_OPTION,
    no_show: bool = _NO_SHOW_OPTION,
    pylib: bool = _PYLIB_OPTION,
    max_bacon: Optional[int] = _MAX_BACON_OPTION,
    max_module_depth: Optional[int] = _MAX_MODULE_DEPTH_OPTION,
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
        dot_output=dot_output,
        no_output=no_output,
        no_show=no_show,
        pylib=pylib,
        max_bacon=max_bacon,
        max_module_depth=max_module_depth,
    )
    return _run(args)


def _run(args) -> int:
    """Execute the prepared command."""
    command = require_executable('pydeps', install_hint='Install pydeps first.')
    if not command:
        return 1

    output_path = ensure_output_file(args.dot_output)

    args_list = [command, *args.targets, '--dot-output', str(output_path)]
    if args.no_output:
        args_list.append('--no-output')
    if args.no_show:
        args_list.append('--no-show')
    if args.pylib:
        args_list.append('--pylib')
    if args.max_bacon is not None:
        args_list.extend(['--max-bacon', str(args.max_bacon)])
    if args.max_module_depth is not None:
        args_list.extend(['--max-module-depth', str(args.max_module_depth)])

    env = apply_pythonpath()
    exit_code = run_labeled_command('Running pydeps', args_list, cwd=SCRIPT_ROOT, env=env)
    emit_line(f'Dot: {format_path(output_path, SCRIPT_ROOT)}')
    return exit_code


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
