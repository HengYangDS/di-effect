"""Run pytest benchmarks with repo defaults."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import cast

import di_effect_tooling.tests.benchmarks as benchmarks
import di_effect_tooling.tests.run_args as test_run_args
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_OUTPUT = benchmarks.DEFAULT_OUTPUT

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run pytest benchmarks with repo defaults.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PYTEST_ARGS_OPTION: Optional[List[str]] = cast(
    Optional[List[str]],
    test_run_args.PYTEST_ARGS.option(test_run_args.test_run_defaults()),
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
    """Run the command."""
    return run_prepared_command(
        locals(),
        overrides={'remainder': benchmarks.normalize_remainder(list(getattr(ctx, 'args', [])))},
        runner=benchmarks.run,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
