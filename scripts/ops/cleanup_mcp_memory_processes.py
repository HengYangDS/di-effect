"""Terminate MCP memory processes that may keep stale DB handles."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.process.commands import resolve_windows_powershell_host
from di_effect_tooling.repo.bootstrap import bootstrap_script

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))

_TARGET_SUBSTRINGS = (
    '@j0hanz/memory-mcp',
    'memory-mcp',
    'mcp-server-memory',
)

# ============================================================================
# Helpers
# ============================================================================


def _is_memory_mcp_command(command_line: str) -> bool:
    """Return True when command line looks like a memory-MCP server process."""
    normalized = (command_line or '').strip().lower()
    if not normalized:
        return False
    return any(token in normalized for token in _TARGET_SUBSTRINGS)


def _list_processes() -> List[Tuple[int, str]]:
    """List process ids and command lines."""
    if os.name == 'nt':
        return _list_processes_windows()
    return _list_processes_posix()


def _list_processes_windows() -> List[Tuple[int, str]]:
    """List process metadata on Windows using PowerShell CIM."""
    command = [
        _resolve_windows_powershell(),
        '-NoProfile',
        '-Command',
        (
            '[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;'
            'Get-CimInstance Win32_Process | '
            'Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress'
        ),
    ]
    result = subprocess.run(  # noqa: S603
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    raw = (result.stdout or '').strip()
    if not raw:
        return []
    try:
        payload = json.loads(raw)
    except ValueError:
        return []
    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list):
        return []
    rows: List[Tuple[int, str]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        process_id = item.get('ProcessId')
        command_line = item.get('CommandLine')
        if not isinstance(process_id, int):
            continue
        if not isinstance(command_line, str):
            command_line = ''
        rows.append((process_id, command_line))
    return rows


def _resolve_windows_powershell() -> str:
    """Resolve a usable PowerShell executable on Windows hosts."""
    return str(resolve_windows_powershell_host())


def _list_processes_posix() -> List[Tuple[int, str]]:
    """List process metadata on POSIX systems."""
    command = ['ps', '-eo', 'pid=,args=']
    result = subprocess.run(  # noqa: S603
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        universal_newlines=True,
        check=False,
    )
    if result.returncode != 0:
        return []
    rows: List[Tuple[int, str]] = []
    for line in (result.stdout or '').splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        pieces = stripped.split(None, 1)
        if not pieces:
            continue
        try:
            process_id = int(pieces[0])
        except ValueError:
            continue
        command_line = pieces[1] if len(pieces) > 1 else ''
        rows.append((process_id, command_line))
    return rows


def _collect_target_pids(processes: Sequence[Tuple[int, str]], current_pid: int) -> List[int]:
    """Collect PIDs that match memory-MCP patterns and are safe to kill."""
    targets: List[int] = []
    for process_id, command_line in processes:
        if process_id == current_pid:
            continue
        if not _is_memory_mcp_command(command_line):
            continue
        targets.append(process_id)
    return sorted(set(targets))


def _kill_pid(process_id: int) -> bool:
    """Terminate a process id and return whether the operation succeeded."""
    if os.name == 'nt':
        result = subprocess.run(  # noqa: S603
            ['taskkill', '/PID', str(process_id), '/F'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            check=False,
        )
        return result.returncode == 0
    try:
        os.kill(process_id, signal.SIGTERM)
    except OSError:
        return False
    return True


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """CLI entrypoint."""
    dry_run = '--dry-run' in sys.argv[1:]
    current_pid = os.getpid()
    try:
        targets = _collect_target_pids(_list_processes(), current_pid)
    except RuntimeError as exc:
        emit_line(str(exc))
        return 1
    if not targets:
        emit_line('No memory MCP processes detected.')
        return 0
    emit_line('Memory MCP processes detected:')
    for process_id in targets:
        emit_line(f'- {process_id}')
    if dry_run:
        emit_line('Dry-run mode enabled; no processes terminated.')
        return 0
    failures: List[int] = []
    for process_id in targets:
        if not _kill_pid(process_id):
            failures.append(process_id)
    if failures:
        emit_line('Failed to terminate process ids:')
        for process_id in failures:
            emit_line(f'- {process_id}')
        return 1
    emit_line('Memory MCP process cleanup completed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
