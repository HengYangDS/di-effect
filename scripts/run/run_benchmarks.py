"""Run pytest benchmarks with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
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
from scripts._shared._script_utils import apply_pythonpath
from scripts._shared._script_utils import format_path

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_OUTPUT = SCRIPT_ROOT / 'var' / 'benchmarks' / 'latest.json'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run pytest benchmarks with repo defaults.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION = typer.Option(
    None,
    '--pytest-args',
    help='Additional pytest args (repeatable).',
)

OUTPUT_OPTION = typer.Option(
    DEFAULT_OUTPUT,
    '--output',
    '-o',
    help='Benchmark JSON output path.',
)

BENCHMARK_ONLY_OPTION = typer.Option(
    True,
    '--benchmark-only/--no-benchmark-only',
    help='Run only benchmark-marked tests.',
)

PRINT_ONLY_OPTION = typer.Option(
    False,
    '--print-only',
    help='Print the pytest command and exit.',
)


@app.command()
def run(
    ctx: typer.Context,
    output: Optional[Path] = OUTPUT_OPTION,
    pytest_args: Optional[List[str]] = PYTEST_ARGS_OPTION,
    benchmark_only: bool = BENCHMARK_ONLY_OPTION,
    print_only: bool = PRINT_ONLY_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    args = SimpleNamespace(
        output=output,
        pytest_args=pytest_args,
        benchmark_only=benchmark_only,
        print_only=print_only,
    )
    apply_cli_options(
        ctx,
        args,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    output_path = _resolve_output_path(args.output)
    command = _build_command(args, output_path, _normalize_remainder(list(ctx.args)))
    if args.print_only:
        emit_line(' '.join(command))
        return 0
    env = apply_pythonpath()
    result = subprocess.run(command, cwd=str(SCRIPT_ROOT), env=env, check=False)
    emit_line(f'Output: {format_path(output_path, SCRIPT_ROOT)}')
    return result.returncode


# ============================================================================
# Helpers
# ============================================================================


def _normalize_remainder(raw_args: List[str]) -> List[str]:
    remainder = list(raw_args)
    if remainder and remainder[0] == 'run':
        remainder = remainder[1:]
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return remainder


def _resolve_output_path(output: Optional[Path]) -> Path:
    output_path = Path(output or DEFAULT_OUTPUT).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    return output_path


def _build_command(args, output_path: Path, remainder: List[str]) -> List[str]:
    command = [
        sys.executable,
        '-m',
        'pytest',
        'tests/benchmarks',
        '-o',
        'addopts=',
        '--import-mode=importlib',
        '--benchmark-storage=file://./var/benchmarks',
        '--benchmark-json',
        str(output_path),
    ]
    if args.benchmark_only:
        command.append('--benchmark-only')
    command.extend(args.pytest_args or [])
    command.extend(remainder)
    return command


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
