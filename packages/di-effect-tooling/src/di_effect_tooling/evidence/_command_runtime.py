"""Evidence command runtime helpers.

Responsibility: stream subprocess output with heartbeats and timeout enforcement for evidence sessions.
Usage: imported by ``di_effect_tooling.evidence.session`` when running external commands.
Boundary: subprocess execution only; evidence manifest and latest-index lifecycle stay in ``session``.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import IO
from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.execution.run import start_text_command
from di_effect_tooling.process.commands.results.access import EXTERNAL_TEXT_ERRORS

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _IdleProcessState:
    """Runtime state for one idle streamed evidence subprocess poll."""

    proc: subprocess.Popen
    reader: threading.Thread
    log_handle: Optional[TextIO]
    preview: str
    started: float
    last_output: float
    last_heartbeat: float
    heartbeat_seconds: float
    timeout_seconds: float
    timeout_exit_code: int
    pulse_callback: Optional[Callable[[], None]]


def _run_logged_command(
    command: Sequence[str],
    *,
    env: Optional[Mapping[str, str]],
    cwd: Optional[Path],
    log_handle: Optional[TextIO],
    pulse_callback: Optional[Callable[[], None]],
    heartbeat_env: str,
    heartbeat_default: float,
    timeout_env: str,
    timeout_default: float,
    timeout_exit_code: int,
) -> int:
    started_process = start_text_command(
        command,
        cwd=cwd,
        env=dict(env) if env is not None else None,
        errors=EXTERNAL_TEXT_ERRORS,
    )
    proc = started_process.proc
    output_queue, reader = _start_output_reader(started_process.stdout)
    preview, heartbeat_seconds, timeout_seconds = _command_controls(
        command,
        heartbeat_env=heartbeat_env,
        heartbeat_default=heartbeat_default,
        timeout_env=timeout_env,
        timeout_default=timeout_default,
    )
    return _drain_command_output(
        proc,
        output_queue=output_queue,
        reader=reader,
        log_handle=log_handle,
        preview=preview,
        heartbeat_seconds=heartbeat_seconds,
        timeout_seconds=timeout_seconds,
        timeout_exit_code=timeout_exit_code,
        pulse_callback=pulse_callback,
    )


def _env_float(name: str, *, default: float, minimum: float = 0.0) -> float:
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = float(raw)
    except (TypeError, ValueError):
        value = float(default)
    return value if value >= minimum else minimum


def _command_preview(command: Sequence[str], *, max_parts: int = 6) -> str:
    parts = [str(part) for part in command]
    if len(parts) <= max_parts:
        return ' '.join(parts)
    return '{} ...'.format(' '.join(parts[:max_parts]))


def _command_controls(
    command: Sequence[str],
    *,
    heartbeat_env: str,
    heartbeat_default: float,
    timeout_env: str,
    timeout_default: float,
) -> Tuple[str, float, float]:
    preview = _command_preview(command)
    heartbeat_seconds = _env_float(heartbeat_env, default=heartbeat_default, minimum=0.0)
    timeout_seconds = _env_float(timeout_env, default=timeout_default, minimum=0.0)
    return preview, heartbeat_seconds, timeout_seconds


def _start_output_reader(
    stdout: IO[str],
) -> Tuple['queue.Queue[Optional[str]]', threading.Thread]:
    output_queue: queue.Queue[Optional[str]] = queue.Queue()

    def _reader() -> None:
        try:
            for line in stdout:
                output_queue.put(line)
        finally:
            output_queue.put(None)
            stdout.close()

    reader = threading.Thread(target=_reader, daemon=True)
    reader.start()
    return output_queue, reader


def _emit_command_log(
    message: str,
    *,
    log_handle: Optional[TextIO],
    file: Optional[TextIO] = None,
) -> None:
    emit_line(message, file=file)
    if not log_handle:
        return
    log_handle.write(message + '\n')
    log_handle.flush()


def _terminate_process(proc: subprocess.Popen) -> None:
    proc.terminate()
    try:
        proc.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5.0)


def _handle_idle_process(
    state: _IdleProcessState,
) -> Tuple[Optional[int], float]:
    now = time.monotonic()
    elapsed = now - state.started
    if state.timeout_seconds > 0 and elapsed >= state.timeout_seconds:
        _emit_command_log(
            f'ERROR: Command timed out after {elapsed:.1f}s: {state.preview}',
            log_handle=state.log_handle,
            file=sys.stderr,
        )
        _terminate_process(state.proc)
        state.reader.join(timeout=1.0)
        return state.timeout_exit_code, state.last_heartbeat
    if (
        state.heartbeat_seconds > 0
        and (now - state.last_output) >= state.heartbeat_seconds
        and (now - state.last_heartbeat) >= state.heartbeat_seconds
    ):
        _emit_command_log(
            f'Command still running after {elapsed:.1f}s: {state.preview}',
            log_handle=state.log_handle,
        )
        if state.pulse_callback:
            state.pulse_callback()
        return None, now
    return None, state.last_heartbeat


def _drain_command_output(
    proc: subprocess.Popen,
    *,
    output_queue: 'queue.Queue[Optional[str]]',
    reader: threading.Thread,
    log_handle: Optional[TextIO],
    preview: str,
    heartbeat_seconds: float,
    timeout_seconds: float,
    timeout_exit_code: int,
    pulse_callback: Optional[Callable[[], None]] = None,
) -> int:
    started = time.monotonic()
    last_output = started
    last_heartbeat = started
    poll_timeout = _command_poll_timeout(
        heartbeat_seconds=heartbeat_seconds,
        timeout_seconds=timeout_seconds,
    )
    while True:
        try:
            item = output_queue.get(timeout=poll_timeout)
        except queue.Empty:
            timeout_code, last_heartbeat = _handle_idle_process(
                _IdleProcessState(
                    proc=proc,
                    reader=reader,
                    log_handle=log_handle,
                    preview=preview,
                    started=started,
                    last_output=last_output,
                    last_heartbeat=last_heartbeat,
                    heartbeat_seconds=heartbeat_seconds,
                    timeout_seconds=timeout_seconds,
                    timeout_exit_code=timeout_exit_code,
                    pulse_callback=pulse_callback,
                )
            )
            if timeout_code is not None:
                return timeout_code
            if proc.poll() is not None and output_queue.empty():
                break
            continue
        if item is None:
            if proc.poll() is not None:
                break
            continue
        if log_handle:
            log_handle.write(item)
            log_handle.flush()
        sys.stdout.write(item)
        sys.stdout.flush()
        last_output = time.monotonic()
    reader.join(timeout=1.0)
    return proc.wait()


def _command_poll_timeout(*, heartbeat_seconds: float, timeout_seconds: float) -> float:
    intervals = [0.5]
    if heartbeat_seconds > 0:
        intervals.append(max(heartbeat_seconds / 2.0, 0.01))
    if timeout_seconds > 0:
        intervals.append(max(timeout_seconds / 4.0, 0.01))
    return min(intervals)
