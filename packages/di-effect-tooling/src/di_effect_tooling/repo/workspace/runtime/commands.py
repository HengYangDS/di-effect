"""Workspace subprocess helpers.

Responsibility: Execute and report local workspace maintenance subprocesses.
Usage: Import from concrete workspace command modules that need git or command-plane dispatch.
Boundary: Process execution only; command semantics stay with callers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_ok

# ============================================================================
# Public API
# ============================================================================


def run_workspace_command(command: Sequence[str], *, cwd: Path, label: str) -> int:
    """Run one workspace subprocess and emit a compact failure message."""
    result = run_command(command, cwd=cwd, capture_output=True, encoding='utf-8')
    if command_ok(result):
        return 0
    detail = command_detail(result) or 'unknown'
    emit_line(f'{label} failed: {detail}')
    return command_exit_code(result)
