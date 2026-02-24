"""Run pip-audit with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_cli.runtime import run_app
from di_effect_cli.runtime import typer
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._config import CONFIG_OPTION
from scripts._shared._config import CONFIG_SECTION_OPTION
from scripts._shared._config import LOG_JSON_OPTION
from scripts._shared._config import apply_cli_options
from scripts._shared._script_utils import format_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_REQUIREMENTS = SCRIPT_ROOT / '.config' / 'requirements' / 'requirements-dev.lock'
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'reports' / 'security' / 'pip-audit.json'
DEFAULT_CACHE_DIR = SCRIPT_ROOT / 'var' / 'cache' / 'pip-audit'
DEFAULT_TIMEOUT = 600

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(help='Run pip-audit with repo defaults.', add_completion=False)

_REQUIREMENTS_OPTION = typer.Option(
    None,
    '--requirements',
    '-r',
    help='Requirement file(s) to audit (defaults to requirements-dev.lock).',
)
_OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Output report path.',
)
_FORMAT_OPTION = typer.Option(
    'json',
    '--format',
    '-f',
    help='Output format.',
)
_NO_DEPS_OPTION = typer.Option(
    True,
    '--no-deps/--resolve-deps',
    help='Skip dependency resolution (recommended for lock files).',
)
_SERVICE_OPTION = typer.Option(
    None,
    '--service',
    '-s',
    help='Vulnerability service override.',
)
_TIMEOUT_OPTION = typer.Option(
    DEFAULT_TIMEOUT,
    '--timeout',
    help='Socket timeout in seconds.',
)
_CACHE_DIR_OPTION = typer.Option(
    DEFAULT_CACHE_DIR,
    '--cache-dir',
    help='HTTP cache directory override.',
)
_PROGRESS_SPINNER_OPTION = typer.Option(
    None,
    '--progress-spinner',
    help='Progress spinner mode (on/off).',
)


@app.command()
def run(  # noqa: PLR0913 - CLI options surface
    ctx: typer.Context,
    requirements: Optional[List[Path]] = _REQUIREMENTS_OPTION,
    output: Optional[Path] = _OUTPUT_OPTION,
    format: str = _FORMAT_OPTION,
    no_deps: bool = _NO_DEPS_OPTION,
    service: Optional[str] = _SERVICE_OPTION,
    timeout: Optional[int] = _TIMEOUT_OPTION,
    cache_dir: Optional[Path] = _CACHE_DIR_OPTION,
    progress_spinner: Optional[str] = _PROGRESS_SPINNER_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        requirements=requirements,
        output=output,
        format=format,
        no_deps=no_deps,
        service=service,
        timeout=timeout,
        cache_dir=cache_dir,
        progress_spinner=progress_spinner,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )

    req_paths = _resolve_requirements(args.requirements)
    if not _validate_requirement_paths(req_paths):
        return 1

    command = _resolve_command()
    if not command:
        return 1

    output_path = _resolve_output_path(args.output)
    cache_dir = _resolve_cache_dir(args.cache_dir)
    args_list = _build_args(command, req_paths, args, output_path, cache_dir)
    result = subprocess.run(args_list, check=False)
    if output_path:
        emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return result.returncode


# ============================================================================
# Helpers
# ============================================================================


def _resolve_requirements(requirements: Optional[List[Path]]) -> List[Path]:
    req_files = requirements or [DEFAULT_REQUIREMENTS]
    return [Path(path).resolve() for path in req_files]


def _validate_requirement_paths(req_paths: List[Path]) -> bool:
    for path in req_paths:
        if not path.exists():
            emit_line(f'Requirements not found: {format_path(path, SCRIPT_ROOT)}')
            return False
    return True


def _resolve_command() -> Optional[str]:
    command = shutil.which('pip-audit')
    if not command:
        emit_line('pip-audit is not available. Install pip-audit first.')
        return None
    return command


def _resolve_output_path(output: Optional[Path]) -> Optional[Path]:
    if not output:
        return None
    output_path = Path(output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


def _build_args(
    command: str,
    req_paths: List[Path],
    args,
    output_path: Optional[Path],
    cache_dir: Optional[Path],
) -> List[str]:
    args_list = [command]
    for req_path in req_paths:
        args_list.extend(['-r', str(req_path)])
    if args.format:
        args_list.extend(['-f', args.format])
    if output_path:
        args_list.extend(['-o', str(output_path)])
    if args.no_deps:
        args_list.append('--no-deps')
    if args.service:
        args_list.extend(['-s', args.service])
    if args.timeout is not None:
        args_list.extend(['--timeout', str(args.timeout)])
    if cache_dir:
        args_list.extend(['--cache-dir', str(cache_dir)])
    if args.progress_spinner:
        args_list.extend(['--progress-spinner', str(args.progress_spinner)])
    return args_list


def _resolve_cache_dir(cache_dir: Optional[Path]) -> Optional[Path]:
    if not cache_dir:
        return None
    resolved = Path(cache_dir).resolve()
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
