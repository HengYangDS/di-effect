"""Validate the runbook CLI inventory block.

Responsibility: run the tracked runbook inventory sync in check mode under the active interpreter.
Usage: invoke via ``di-effect docs inventory check``.
Boundary: argument validation and subprocess dispatch only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import Optional
from typing import Sequence

from di_effect_tooling.cli.reporting.checks.command_lifecycle import run_no_arg_check_cli
from di_effect_tooling.cli.reporting.checks.report import emit_check_error
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

CHECK_TITLE = 'CLI inventory'
CHECK_USAGE = build_command_plane_tool_text('docs.inventory.check')
CHECK_DESCRIPTION = (
    'Check that the runbook CLI inventory is synchronized with tracked CLI surfaces.'
)
_SYNC_MODULE = 'di_effect_tooling.repo.docs.governance.cli.runbook_inventory'

# ============================================================================
# Private Helpers
# ============================================================================


def _run_inventory_check() -> int:
    root = repo_root()
    try:
        command = build_required_command_plane_module_command(
            _SYNC_MODULE,
            '--check',
            python_executable=sys.executable,
        )
    except RuntimeError as exc:
        emit_check_error(CHECK_TITLE, reason=str(exc))
        return 2
    completed = run_command(command, cwd=root, env=apply_pythonpath(root=root))
    return command_exit_code(completed)


# ============================================================================
# Main
# ============================================================================


def main(
    argv: Optional[Sequence[str]] = None,
    *,
    command_name: str = CHECK_USAGE,
) -> int:
    """Run the CLI inventory check."""
    return run_no_arg_check_cli(
        CHECK_TITLE,
        argv,
        usage=command_name,
        description=CHECK_DESCRIPTION,
        run_check=_run_inventory_check,
    )
