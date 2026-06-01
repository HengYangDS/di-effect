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
from typing import Annotated

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import cyclopts_app_main
from di_effect_tooling.cli.runtime_support.frameworks.cyclopts import prepare_cyclopts_callback_args
from di_effect_tooling.repo.policy.checks.governance.gitlab.branch import render_gitlab_admin_export
from di_effect_tooling.repo.policy.checks.governance.gitlab.branch import (
    resolve_gitlab_admin_output_path,
)
from di_effect_tooling.repo.runtime.arguments.namespace import require_runtime_namespace
from di_effect_tooling.repo.runtime.artifacts.sync import ArtifactCheckReport
from di_effect_tooling.repo.runtime.artifacts.sync import run_artifact_sync
from di_effect_tooling.repo.runtime.artifacts.sync import text_artifact_projection
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

PUBLIC_COMMAND = build_command_plane_tool_text('repo.branch.gitlab-admin')
_EXPLICIT_OPTIONS = {
    'format_name': ('--format',),
    'output': ('--output',),
    'check': ('--check',),
}

# ============================================================================
# CLI
# ============================================================================

app = cyclopts.App(
    name=PUBLIC_COMMAND,
    help='Export the tracked GitLab branch-governance admin surface.',
    help_formatter='plain',
    version_flags=[],
)


@app.default
def run(
    *,
    format_name: Annotated[
        str,
        cyclopts.Parameter(
            name='--format',
            help='Export format: markdown or json.',
        ),
    ] = 'markdown',
    output: Annotated[
        Path | None,
        cyclopts.Parameter(
            name='--output',
            help='Optional output file path. Defaults to stdout when omitted.',
            show_default=False,
        ),
    ] = None,
    check: Annotated[
        bool,
        cyclopts.Parameter(
            name='--check',
            negative=False,
            help='Check whether the target output file already matches the rendered export.',
            show_default=False,
        ),
    ] = False,
    config_path: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config',
            help='Config file path (prefer TOML; JSON only for tool-native machine mappings).',
            show_default=False,
        ),
    ] = None,
    config_section: Annotated[
        str | None,
        cyclopts.Parameter(
            name='--config-section',
            help='Config section path (TOML tables; JSON key path only for compatibility).',
            show_default=False,
        ),
    ] = None,
    log_json: Annotated[
        bool,
        cyclopts.Parameter(
            name='--log-json',
            negative=False,
            help='Emit JSON logs.',
            show_default=False,
        ),
    ] = False,
) -> int:
    """Export the GitLab admin surface."""
    args = prepare_cyclopts_callback_args(
        locals(),
        explicit_options=_EXPLICIT_OPTIONS,
    )
    return _run(args)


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

main = cyclopts_app_main(app)
