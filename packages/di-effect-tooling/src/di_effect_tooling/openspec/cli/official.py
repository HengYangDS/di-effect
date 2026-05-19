"""Canonical public wrapper for the official OpenSpec CLI.

Responsibility: expose the official OpenSpec lifecycle surface through the repo public command plane.
Usage: invoke via `di-effect repo openspec official ...`.
Boundary: command discovery and passthrough only; OpenSpec remains the lifecycle semantic authority.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from collections.abc import Sequence

from di_effect_tooling.cli.reporting.output import emit_passthrough
from di_effect_tooling.cli.runtime_support.entrypoint import report_cli_error
from di_effect_tooling.process.commands.discovery import resolve_openspec_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stderr
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_HELP_TEMPLATE = """Usage: {command_name} [OFFICIAL_ARGS]...

Canonical command-plane passthrough for the official OpenSpec CLI.

Examples:
  {command_name} list
  {command_name} validate --changes
  {command_name} help

Use `{command_name} help` for the upstream OpenSpec help output.
"""

# ============================================================================
# Private Helpers
# ============================================================================


def _is_local_help_request(args: Sequence[str]) -> bool:
    return not args or tuple(args) in {('--help',), ('-h',)}


# ============================================================================
# Main
# ============================================================================


def main(
    args: Sequence[str],
    *,
    command_name: str = build_command_plane_tool_text('repo.openspec.official'),
) -> int:
    """Run the official OpenSpec CLI through the canonical repo command plane."""
    trailing = [str(token).strip() for token in args if str(token).strip()]
    if _is_local_help_request(trailing):
        emit_passthrough(
            _LOCAL_HELP_TEMPLATE.format(command_name=command_name),
            stream=sys.stdout,
            end='',
        )
        return 0
    try:
        command = [*resolve_openspec_command(strict_powershell_host=True), *trailing]
    except RuntimeError as exc:
        return report_cli_error(str(exc))
    try:
        result = run_command(
            command,
            cwd=repo_root(),
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        return report_cli_error(f'Failed to execute official OpenSpec CLI: {exc}')

    stdout = command_stdout(result)
    stderr = command_stderr(result)
    if stdout:
        emit_passthrough(stdout, stream=sys.stdout, end='' if stdout.endswith('\n') else '\n')
    if stderr:
        emit_passthrough(stderr, stream=sys.stderr, end='' if stderr.endswith('\n') else '\n')
    return command_exit_code(result)
