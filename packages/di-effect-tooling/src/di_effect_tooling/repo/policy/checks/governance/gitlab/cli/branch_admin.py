"""GitLab branch-governance admin export CLI.

Responsibility: expose package-owned export of the tracked GitLab admin surface.
Usage: invoke from the stable script wrapper or focused package CLI tests.
Boundary: CLI option binding and local output handling only; policy rendering lives in the
runtime module.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Optional

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.command import run_local_prepared_command
from di_effect_tooling.cli.runtime_support.config import CONFIG_OPTION
from di_effect_tooling.cli.runtime_support.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.runtime_support.config import LOG_JSON_OPTION
from di_effect_tooling.cli.runtime_support.contracts.surface import check_option
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.cli.runtime_support.entrypoint import typer_app_main
from di_effect_tooling.repo.policy.checks.governance.gitlab.branch import render_gitlab_admin_export
from di_effect_tooling.repo.policy.checks.governance.gitlab.branch import (
    resolve_gitlab_admin_output_path,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Export the tracked GitLab branch-governance admin surface.',
    add_completion=False,
)

FORMAT_OPTION = typer.Option(
    'markdown',
    '--format',
    help='Export format: markdown or json.',
)

OUTPUT_OPTION = typer.Option(
    None,
    '--output',
    help='Optional output file path. Defaults to stdout when omitted.',
)

CHECK_OPTION = check_option(
    help_text='Check whether the target output file already matches the rendered export.',
)


@app.command()
def run(
    ctx: typer.Context,
    format_name: str = FORMAT_OPTION,
    output: Optional[Path] = OUTPUT_OPTION,
    check: bool = CHECK_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Export the GitLab admin surface."""
    return run_local_prepared_command(locals(), runner=_run)


# ============================================================================
# Private Helpers
# ============================================================================


def _run(args: object) -> int:
    cli_args = require_runtime_namespace(args)
    root = repo_root()
    output_path = resolve_gitlab_admin_output_path(root, cli_args.output)
    try:
        rendered = render_gitlab_admin_export(str(cli_args.format_name))
    except ValueError as exc:
        emit_line(f'ERROR: {exc!s}', file=sys.stderr)
        return 2

    if cli_args.check:
        if output_path is None:
            emit_line('ERROR: --check requires --output', file=sys.stderr)
            return 2
        return run_artifact_sync(
            [text_artifact_projection(root, output_path, rendered)],
            check=True,
            report=ArtifactCheckReport(
                success_message=f'{output_path} is up to date.',
                failure_file=sys.stderr,
            ),
        )

    if output_path is None:
        sys.stdout.write(rendered)
        return 0

    return run_artifact_sync(
        [text_artifact_projection(root, output_path, rendered)],
        check=False,
        write_message='Wrote {path}',
    )


# ============================================================================
# Main
# ============================================================================

main = typer_app_main(app)
