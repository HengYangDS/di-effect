"""Run docstr-coverage with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.lint.paths import DOCSTR_COVERAGE_CONFIG
from di_effect_tooling.process.commands import require_executable
from di_effect_tooling.process.commands import resolve_config_path
from di_effect_tooling.process.commands import run_command
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.paths.formatting import format_path
from di_effect_tooling.repo.paths.output import ensure_output_file
from di_effect_tooling.workflow.steps import run_labeled_command

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / DOCSTR_COVERAGE_CONFIG
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'quality' / 'docstr-coverage.txt'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run docstr-coverage with repo defaults.', add_completion=False)

_CONFIG_OPTION = typer.Option(
    DEFAULT_CONFIG,
    '--docstr-config',
    help='docstr-coverage config path.',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Output report path (stdout is captured to this file).',
)
_PATHS_ARG = typer.Argument(
    None,
    help='Paths to scan (overrides config paths).',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[Path]] = _PATHS_ARG,
    config: Path = _CONFIG_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    args = SimpleNamespace(
        paths=paths,
        config=config,
        output=output,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    config_file = resolve_config_path(args.config, root=SCRIPT_ROOT)
    if not config_file:
        return 1

    command = require_executable(
        'docstr-coverage',
        install_hint='Install docstr-coverage first.',
    )
    if not command:
        return 1

    args_list = [command, '--config', str(config_file)]
    if args.paths:
        args_list.extend([str(path) for path in args.paths])

    env = dict(os.environ)
    env.setdefault('PYTHONIOENCODING', 'utf-8')
    env.setdefault('PYTHONUTF8', '1')

    output_path = ensure_output_file(args.output) if args.output else None
    if output_path:
        with output_path.open('w', encoding='utf-8') as handle:
            result = _run_with_stdout(args_list, env=env, cwd=SCRIPT_ROOT, handle=handle)
        emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
        return result

    return run_labeled_command('Running docstr-coverage', args_list, cwd=SCRIPT_ROOT, env=env)


# ============================================================================
# Helpers
# ============================================================================


def _run_with_stdout(command: List[str], *, env: dict, cwd: Path, handle) -> int:
    """Run a command and direct stdout to an open file handle."""
    return run_command(command, cwd=cwd, env=env, stdout=handle).returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
