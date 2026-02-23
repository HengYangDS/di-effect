"""Run Bandit security checks with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import format_path
from scripts._shared._typer import run_app
from scripts._shared._typer import typer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_CONFIG = SCRIPT_ROOT / '.config' / 'lint' / 'bandit.toml'
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'security' / 'bandit.json'
DEFAULT_TARGETS = [
    SCRIPT_ROOT / 'packages',
    SCRIPT_ROOT / 'scripts',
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
    help='Targets to scan (defaults to packages/ and scripts/).',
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
    args = SimpleNamespace(
        targets=targets,
        config=config,
        output=output,
        format=format,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    config_file = Path(args.config).resolve()
    if not config_file.exists():
        typer.echo(f'Config not found: {format_path(config_file, SCRIPT_ROOT)}')
        return 1

    command = shutil.which('bandit')
    if not command:
        typer.echo('bandit is not available. Install bandit first.')
        return 1

    target_paths = args.targets or DEFAULT_TARGETS
    target_paths = [Path(path).resolve() for path in target_paths]

    output_path = Path(args.output).resolve() if args.output else None
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    args_list = [command, '-c', str(config_file), '-r', *[str(path) for path in target_paths]]
    if args.format:
        args_list.extend(['-f', args.format])
    if output_path:
        args_list.extend(['-o', str(output_path)])

    env = apply_pythonpath()
    result = subprocess.run(args_list, check=False, env=env)

    if output_path:
        typer.echo(f'Output: {format_path(output_path, SCRIPT_ROOT)}')

    return result.returncode


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
