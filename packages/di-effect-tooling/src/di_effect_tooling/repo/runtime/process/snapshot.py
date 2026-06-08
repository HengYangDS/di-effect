"""Host process snapshot helpers.

Responsibility: capture normalized process-table views and cwd lookups for repo tooling.
Usage: import from worktree or control-plane logic that needs local process inspection.
Boundary: host process inspection only; no repo policy, coordination, or mutation semantics.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path

from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.process.commands.results.access import command_stdout

# ============================================================================
# Types and Constants
# ============================================================================

ProcessSnapshot = Sequence[tuple[int, str]]

_LSOF_MIN_LINE_COUNT = 2
_LSOF_CWD_START_INDEX = 8
_LSOF_MIN_FIELD_COUNT = _LSOF_CWD_START_INDEX + 1

# ============================================================================
# Definition Bindings
# ============================================================================

_CommandRunner = Callable[..., object]

# ============================================================================
# Public API
# ============================================================================


def list_process_snapshot(
    *,
    command_runner: _CommandRunner = run_command,
) -> list[tuple[int, str]]:
    """Return one normalized ``ps`` snapshot as ``(pid, command)`` tuples."""
    try:
        result = command_runner(['ps', 'ax', '-o', 'pid=,command='], capture_output=True)
    except (FileNotFoundError, OSError):
        return []
    if command_exit_code(result, default=0) != 0:
        return []
    snapshot: list[tuple[int, str]] = []
    for raw_line in command_stdout(result).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        pid_token, _, command = line.partition(' ')
        try:
            pid = int(pid_token)
        except ValueError:
            continue
        snapshot.append((pid, command.strip()))
    return snapshot


def resolve_process_cwd(
    pid: int,
    *,
    command_runner: _CommandRunner = run_command,
) -> Path | None:
    """Resolve the current working directory for one process id."""
    proc_cwd = Path('/proc') / str(pid) / 'cwd'
    if proc_cwd.exists():
        try:
            return proc_cwd.resolve()
        except OSError:
            return None
    try:
        result = command_runner(
            ['lsof', '-a', '-d', 'cwd', '-p', str(pid)],
            capture_output=True,
        )
    except (FileNotFoundError, OSError):
        return None
    if command_exit_code(result, default=0) != 0:
        return None
    lines = [line for line in command_stdout(result).splitlines() if line.strip()]
    if len(lines) < _LSOF_MIN_LINE_COUNT:
        return None
    parts = lines[1].split()
    if len(parts) < _LSOF_MIN_FIELD_COUNT:
        return None
    cwd = ' '.join(parts[_LSOF_CWD_START_INDEX:]).strip()
    if not cwd:
        return None
    return Path(cwd)


def resolve_process_start_marker(
    pid: int,
    *,
    command_runner: _CommandRunner = run_command,
) -> str | None:
    """Resolve one stable process start marker for PID reuse checks."""
    if pid <= 0:
        return None
    try:
        result = command_runner(
            ['ps', '-p', str(pid), '-o', 'lstart='],
            capture_output=True,
        )
    except (FileNotFoundError, OSError):
        return None
    if command_exit_code(result, default=0) != 0:
        return None
    marker = ' '.join(command_stdout(result).split()).strip()
    return marker or None
