"""Run mutation tests through the package mutation runtime."""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional

import di_effect_tooling.tests.mutation as mutation_runtime
from di_effect_tooling.cli.runtime_support.command import run_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.evidence.location import EVIDENCE_DIR_OPTION
from di_effect_tooling.evidence.location import EVIDENCE_TAG_OPTION

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run mutation tests with mutmut.',
    add_completion=False,
    context_settings={'allow_extra_args': True, 'ignore_unknown_options': True},
)

PATHS_OPTION = typer.Option(
    mutation_runtime.DEFAULTS.paths,
    '--paths',
    help='Paths to mutate.',
)

RUNNER_OPTION = typer.Option(
    mutation_runtime.DEFAULTS.runner,
    '--runner',
    help='Mutmut runner command.',
)


@app.command()
def run(
    ctx: typer.Context,
    paths: Optional[List[str]] = PATHS_OPTION,
    runner: Optional[str] = RUNNER_OPTION,
    evidence_dir: Optional[str] = EVIDENCE_DIR_OPTION,
    evidence_tag: Optional[str] = EVIDENCE_TAG_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run the command."""
    remainder = list(getattr(ctx, 'args', []))
    if remainder and remainder[0] == '--':
        remainder = remainder[1:]
    return run_prepared_command(
        locals(),
        runner=mutation_runtime.run,
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
