"""Private pre-commit streamed-process helpers."""

# ============================================================================
# Imports
# ============================================================================

import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

import _hook.runtime.process as hook_process_module
from _hook.repo.loading import _load_tooling_commands_module

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_WINDOWS_ARGV_TOO_LONG_WINERROR = 206
_PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS = 20.0
_PRE_COMMIT_COMMAND_TIMEOUT_SECONDS = 0.0
_PRE_COMMIT_COMMAND_TIMEOUT_EXIT_CODE = 124

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _IdleStreamState:
    """Runtime state for one idle streamed pre-commit subprocess poll."""

    command: Sequence[str]
    proc: subprocess.Popen
    reader: threading.Thread
    lines: Sequence[str]
    preview: str
    started: float
    last_output: float
    last_heartbeat: float
    heartbeat_seconds: float
    timeout_seconds: float
    timeout_exit_code: int


@frozen
class _StartedStreamCommand:
    """Runtime state for one active streamed pre-commit subprocess."""

    proc: subprocess.Popen
    lines: List[str]
    stream_queue: 'queue.Queue[Optional[str]]'
    reader: threading.Thread
    started: float
    preview: str
    heartbeat_seconds: float
    timeout_seconds: float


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


def _is_windows_argv_limit_error(exc: OSError) -> bool:
    """Return whether a Windows process launch failed because argv is too long."""
    return int(getattr(exc, 'winerror', -1) or -1) == _WINDOWS_ARGV_TOO_LONG_WINERROR


def _command_preview(command: Sequence[str], *, max_parts: int = 6) -> str:
    """Return a short display string for one subprocess command."""
    parts = [str(part) for part in command]
    if len(parts) <= max_parts:
        return ' '.join(parts)
    return f'{" ".join(parts[:max_parts])} ...'


def _start_stream_reader(
    stdout: TextIO,
) -> Tuple['queue.Queue[Optional[str]]', threading.Thread]:
    """Start one background reader for a subprocess stdout pipe."""
    stream_queue = queue.Queue()  # type: 'queue.Queue[Optional[str]]'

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
    heartbeat_seconds: float,
    timeout_seconds: float,
) -> Tuple[float, str, float, float]:
    """Return timing and liveness controls for one streamed command."""
    return (
        time.monotonic(),
        _command_preview(command),
        max(float(heartbeat_seconds), 0.0),
        max(float(timeout_seconds), 0.0),
    )


def _terminate_process(proc: subprocess.Popen) -> int:
    """Terminate one subprocess with a bounded kill fallback."""
    proc.terminate()
    try:
        return int(proc.wait(timeout=5.0))
    except subprocess.TimeoutExpired:
        proc.kill()
        return int(proc.wait(timeout=5.0))


def _timed_out_stream(
    state: _IdleStreamState,
    *,
    elapsed: float,
) -> subprocess.CompletedProcess:
    """Return the synthetic timeout result for one streamed command."""
    _emit_stream_message(
        f'[pre-commit] ERROR: command timed out after {elapsed:.1f}s: {state.preview}',
        error=True,
    )
    _terminate_process(state.proc)
    state.reader.join(timeout=1.0)
    return _completed_process(
        state.command,
        return_code=state.timeout_exit_code,
        lines=state.lines,
    )


def _should_emit_heartbeat(state: _IdleStreamState, *, now: float) -> bool:
    """Return whether one idle stream poll should emit a heartbeat."""
    return (
        state.heartbeat_seconds > 0
        and (now - state.last_output) >= state.heartbeat_seconds
        and (now - state.last_heartbeat) >= state.heartbeat_seconds
    )


def _handle_idle_stream(
    state: _IdleStreamState,
) -> Tuple[Optional[subprocess.CompletedProcess], float]:
    """Handle one idle poll interval for a streamed command."""
    now = time.monotonic()
    elapsed = now - state.started
    if state.timeout_seconds > 0 and elapsed >= state.timeout_seconds:
        return _timed_out_stream(state, elapsed=elapsed), state.last_heartbeat
    if _should_emit_heartbeat(state, now=now):
        _emit_stream_message(f'[pre-commit] still running after {elapsed:.1f}s: {state.preview}')
        return None, now
    return None, state.last_heartbeat


def _start_stream_command(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]],
    heartbeat_seconds: float,
    timeout_seconds: float,
) -> _StartedStreamCommand:
    """Start one streamed command and capture its control-plane metadata."""
    started_process = hook_process_module._start_text_stream(
        command,
        cwd=cwd,
        env=env,
        errors=_load_tooling_commands_module().EXTERNAL_TEXT_ERRORS,
    )
    stream_queue, reader = _start_stream_reader(started_process.stdout)
    started, preview, heartbeat_seconds, timeout_seconds = _stream_command_controls(
        command,
        heartbeat_seconds=heartbeat_seconds,
        timeout_seconds=timeout_seconds,
    )
    return _StartedStreamCommand(
        proc=started_process.proc,
        lines=[],
        stream_queue=stream_queue,
        reader=reader,
        started=started,
        preview=preview,
        heartbeat_seconds=heartbeat_seconds,
        timeout_seconds=timeout_seconds,
    )


def _idle_stream_state(
    command: Sequence[str],
    *,
    started_command: _StartedStreamCommand,
    last_output: float,
    last_heartbeat: float,
    timeout_exit_code: int,
) -> _IdleStreamState:
    """Return one idle-poll state payload from the active stream runtime."""
    return _IdleStreamState(
        command=command,
        proc=started_command.proc,
        reader=started_command.reader,
        lines=started_command.lines,
        preview=started_command.preview,
        started=started_command.started,
        last_output=last_output,
        last_heartbeat=last_heartbeat,
        heartbeat_seconds=started_command.heartbeat_seconds,
        timeout_seconds=started_command.timeout_seconds,
        timeout_exit_code=timeout_exit_code,
    )


def _stream_queue_drained(
    started_command: _StartedStreamCommand,
) -> bool:
    """Return whether the subprocess ended and the reader queue is fully drained."""
    return started_command.proc.poll() is not None and started_command.stream_queue.empty()


def _consume_stream_item(
    item: Optional[str],
    *,
    started_command: _StartedStreamCommand,
) -> Tuple[bool, Optional[float]]:
    """Consume one queued stream item and report break/output state."""
    if item is None:
        return started_command.proc.poll() is not None, None
    started_command.lines.append(item)
    sys.stdout.write(item)
    sys.stdout.flush()
    return False, time.monotonic()


def _handle_stream_queue_timeout(
    command: Sequence[str],
    *,
    started_command: _StartedStreamCommand,
    last_output: float,
    last_heartbeat: float,
    timeout_exit_code: int,
) -> Tuple[Optional[subprocess.CompletedProcess], float, bool]:
    """Handle one queue-timeout poll cycle for a streamed command."""
    timeout_result, next_heartbeat = _handle_idle_stream(
        _idle_stream_state(
            command,
            started_command=started_command,
            last_output=last_output,
            last_heartbeat=last_heartbeat,
            timeout_exit_code=timeout_exit_code,
        )
    )
    return (
        timeout_result,
        next_heartbeat,
        _stream_queue_drained(started_command),
    )


def _finalize_stream_command(
    command: Sequence[str],
    *,
    started_command: _StartedStreamCommand,
) -> subprocess.CompletedProcess:
    """Join the reader and return the final completed-process payload."""
    started_command.reader.join(timeout=1.0)
    return _completed_process(
        command,
        return_code=int(started_command.proc.wait()),
        lines=started_command.lines,
    )


def _stream_command_with_heartbeat(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
    heartbeat_seconds: float,
    timeout_seconds: float,
    timeout_exit_code: int,
) -> subprocess.CompletedProcess:
    """Run one command with live output, silence heartbeats, and optional timeout."""
    started_command = _start_stream_command(
        command,
        cwd=cwd,
        env=env,
        heartbeat_seconds=heartbeat_seconds,
        timeout_seconds=timeout_seconds,
    )
    last_output = started_command.started
    last_heartbeat = started_command.started
    while True:
        try:
            item = started_command.stream_queue.get(timeout=0.5)
        except queue.Empty:
            timeout_result, last_heartbeat, queue_drained = _handle_stream_queue_timeout(
                command,
                started_command=started_command,
                last_output=last_output,
                last_heartbeat=last_heartbeat,
                timeout_exit_code=timeout_exit_code,
            )
            if timeout_result is not None:
                return timeout_result
            if queue_drained:
                break
            continue
        should_break, next_output = _consume_stream_item(
            item,
            started_command=started_command,
        )
        if next_output is not None:
            last_output = next_output
        if should_break:
            break
    return _finalize_stream_command(
        command,
        started_command=started_command,
    )


def _stream_command_runner(
    command: List[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Run one streamed command with the repo-standard heartbeat policy."""
    return _stream_command_with_heartbeat(
        command,
        cwd=cwd,
        env=env,
        heartbeat_seconds=_PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS,
        timeout_seconds=_PRE_COMMIT_COMMAND_TIMEOUT_SECONDS,
        timeout_exit_code=_PRE_COMMIT_COMMAND_TIMEOUT_EXIT_CODE,
    )
