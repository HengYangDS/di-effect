#!/usr/bin/env python
"""Private pre-commit runtime helpers.

Responsibility: centralize streamed subprocess execution and retry behavior for the pre-commit hook.
Usage: imported only by the sibling pre-commit entrypoint.
Boundary: local process execution and stdout/stderr streaming only.
"""

# ============================================================================
# Imports
# ============================================================================

import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

from _repo_env import load_tooling_commands_module

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _completed_process(
    command: Sequence[str],
    *,
    return_code: int,
    lines: Sequence[str],
) -> subprocess.CompletedProcess:
    """Build one completed-process object from streamed command output."""
    return subprocess.CompletedProcess(
        list(command),
        return_code,
        stdout=''.join(lines),
        stderr='',
    )


def _command_preview(command: Sequence[str], *, max_parts: int = 6) -> str:
    """Return a short display string for one subprocess command."""
    parts = [str(part) for part in command]
    if len(parts) <= max_parts:
        return ' '.join(parts)
    return '{0} ...'.format(' '.join(parts[:max_parts]))


def _start_stream_reader(
    stdout: TextIO,
) -> Tuple['queue.Queue[Optional[str]]', threading.Thread]:
    """Start one background reader for a subprocess stdout pipe."""
    stream_queue: 'queue.Queue[Optional[str]]' = queue.Queue()

    def _reader() -> None:
        try:
            for line in stdout:
                stream_queue.put(line)
        finally:
            stream_queue.put(None)
            stdout.close()

    reader = threading.Thread(target=_reader, daemon=True)
    reader.start()
    return stream_queue, reader


def _emit_stream_message(message: str, *, error: bool = False) -> None:
    """Emit one liveness message to stdout or stderr."""
    stream = sys.stderr if error else sys.stdout
    stream.write(message + '\n')
    stream.flush()


def _stream_command_controls(
    command: Sequence[str],
    *,
    env_float: Callable[..., float],
    heartbeat_env_name: str,
    heartbeat_default: float,
    timeout_env_name: str,
    timeout_default: float,
) -> Tuple[float, str, float, float]:
    """Return timing and liveness controls for one streamed command."""
    started = time.monotonic()
    preview = _command_preview(command)
    heartbeat_seconds = env_float(
        heartbeat_env_name,
        default=heartbeat_default,
        minimum=0.0,
    )
    timeout_seconds = env_float(
        timeout_env_name,
        default=timeout_default,
        minimum=0.0,
    )
    return started, preview, heartbeat_seconds, timeout_seconds


def _terminate_process(proc: subprocess.Popen) -> int:
    """Terminate one subprocess with a bounded kill fallback."""
    proc.terminate()
    try:
        return int(proc.wait(timeout=5.0))
    except subprocess.TimeoutExpired:
        proc.kill()
        return int(proc.wait(timeout=5.0))


def _handle_idle_stream(  # noqa: PLR0913 - explicit heartbeat state
    command: Sequence[str],
    *,
    proc: subprocess.Popen,
    reader: threading.Thread,
    lines: Sequence[str],
    preview: str,
    started: float,
    last_output: float,
    last_heartbeat: float,
    heartbeat_seconds: float,
    timeout_seconds: float,
    timeout_exit_code: int,
) -> Tuple[Optional[subprocess.CompletedProcess], float]:
    """Handle one idle poll interval for a streamed command."""
    now = time.monotonic()
    elapsed = now - started
    if timeout_seconds > 0 and elapsed >= timeout_seconds:
        _emit_stream_message(
            '[pre-commit] ERROR: command timed out after {0:.1f}s: {1}'.format(
                elapsed,
                preview,
            ),
            error=True,
        )
        _terminate_process(proc)
        reader.join(timeout=1.0)
        return (
            _completed_process(
                command,
                return_code=timeout_exit_code,
                lines=lines,
            ),
            last_heartbeat,
        )
    if (
        heartbeat_seconds > 0
        and (now - last_output) >= heartbeat_seconds
        and (now - last_heartbeat) >= heartbeat_seconds
    ):
        _emit_stream_message(
            '[pre-commit] still running after {0:.1f}s: {1}'.format(
                elapsed,
                preview,
            )
        )
        return None, now
    return None, last_heartbeat


def _stream_command_with_heartbeat(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
    env_float: Callable[..., float],
    heartbeat_env_name: str,
    heartbeat_default: float,
    timeout_env_name: str,
    timeout_default: float,
    timeout_exit_code: int,
) -> subprocess.CompletedProcess:
    """Run one command with live output, silence heartbeats, and optional timeout."""
    proc = subprocess.Popen(  # noqa: S603 - hook builds the command vector explicitly
        list(command),
        cwd=str(cwd),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        encoding='utf-8',
        errors=load_tooling_commands_module().EXTERNAL_TEXT_ERRORS,
        bufsize=1,
    )
    stdout = proc.stdout
    if stdout is None:
        raise RuntimeError('Expected stdout pipe for pre-commit subprocess')
    lines: List[str] = []
    stream_queue, reader = _start_stream_reader(stdout)
    started, preview, heartbeat_seconds, timeout_seconds = _stream_command_controls(
        command,
        env_float=env_float,
        heartbeat_env_name=heartbeat_env_name,
        heartbeat_default=heartbeat_default,
        timeout_env_name=timeout_env_name,
        timeout_default=timeout_default,
    )
    last_output = started
    last_heartbeat = started
    while True:
        try:
            item = stream_queue.get(timeout=0.5)
        except queue.Empty:
            timeout_result, last_heartbeat = _handle_idle_stream(
                command,
                proc=proc,
                reader=reader,
                lines=lines,
                preview=preview,
                started=started,
                last_output=last_output,
                last_heartbeat=last_heartbeat,
                heartbeat_seconds=heartbeat_seconds,
                timeout_seconds=timeout_seconds,
                timeout_exit_code=timeout_exit_code,
            )
            if timeout_result is not None:
                return timeout_result
            if proc.poll() is not None and stream_queue.empty():
                break
            continue
        if item is None:
            if proc.poll() is not None:
                break
            continue
        lines.append(item)
        sys.stdout.write(item)
        sys.stdout.flush()
        last_output = time.monotonic()
    reader.join(timeout=1.0)
    return _completed_process(
        command,
        return_code=int(proc.wait()),
        lines=lines,
    )


def _is_index_lock_conflict(result: subprocess.CompletedProcess) -> bool:
    """Return whether command output indicates git index lock contention."""
    combined = f'{result.stdout or ""}\n{result.stderr or ""}'.lower()
    return (
        'index.lock' in combined
        and 'unable to create' in combined
        and 'another git process seems to be running' in combined
    )


def _run_with_index_lock_retry_result(
    command: List[str],
    *,
    repo_root: Path,
    env: Optional[Dict[str, str]] = None,
    retries: int,
    retry_base_seconds: float,
    stream_runner: Callable[..., subprocess.CompletedProcess],
    reap_stale_index_lock: Callable[[Path], bool],
) -> subprocess.CompletedProcess:
    """Run one streamed command with bounded retries and return the final result."""
    return _run_with_index_lock_retry_operation(
        operation=lambda: stream_runner(command, cwd=repo_root, env=env),
        preview_command=command,
        retries=retries,
        retry_base_seconds=retry_base_seconds,
        reap_stale_index_lock=reap_stale_index_lock,
        repo_root=repo_root,
    )


def _run_with_index_lock_retry_operation(
    *,
    operation: Callable[[], subprocess.CompletedProcess],
    preview_command: Sequence[str],
    retries: int,
    retry_base_seconds: float,
    reap_stale_index_lock: Callable[[Path], bool],
    repo_root: Path,
) -> subprocess.CompletedProcess:
    """Run one completed-process operation with bounded index-lock retries."""
    last_result = _completed_process(preview_command, return_code=1, lines=[])
    for attempt in range(1, retries + 1):
        result = operation()
        last_result = result
        if result.returncode == 0:
            return result
        if not _is_index_lock_conflict(result):
            return result
        if attempt == retries:
            return result
        reap_stale_index_lock(repo_root)
        backoff = retry_base_seconds * attempt
        sys.stderr.write(
            'WARN: pre-commit encountered git index.lock contention; '
            f'retrying in {backoff:.1f}s ({attempt}/{retries}).\n'
        )
        time.sleep(backoff)
    return last_result


def _is_windows_argv_limit_error(exc: OSError, *, winerror_value: int) -> bool:
    """Return whether one Windows process launch failed because argv is too long."""
    return int(getattr(exc, 'winerror', -1) or -1) == int(winerror_value)
