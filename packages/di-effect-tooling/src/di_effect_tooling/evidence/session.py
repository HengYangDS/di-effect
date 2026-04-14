"""Evidence logging helpers for repo scripts.

Responsibility: Capture evidence metadata and write run artifacts.
Usage: Use EvidenceSession or record_assumption in tooling scripts.
Boundary: Local filesystem writes only; no external network access.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import platform
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import IO
from typing import Any
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple
from typing import cast

from di_effect_stdlib.config.loaders.files import load_json_document
from di_effect_stdlib.config.loaders.files import load_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import EVIDENCE_DIR_ENV
from di_effect_tooling.cli.runtime import EVIDENCE_LOG_ENV
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_head_sha
from di_effect_tooling.process.commands import EXTERNAL_TEXT_ERRORS
from di_effect_tooling.repo.agent_coordination import emit_agent_pulse
from di_effect_tooling.repo.agent_telemetry import emit_telemetry_event
from di_effect_tooling.repo.paths.directories import (
    resolve_evidence_dir as resolve_repo_evidence_dir,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EvidenceSession',
    'EVIDENCE_DIR_OPTION',
    'EVIDENCE_TAG_OPTION',
    'assumptions_path',
    'load_assumptions',
    'record_assumption',
    'resolve_evidence_dir',
    'update_latest_index',
    'validate_evidence_options',
]

# ============================================================================
# Types and Constants
# ============================================================================

COMMAND_HEARTBEAT_SECONDS_ENV = 'DI_EFFECT_COMMAND_HEARTBEAT_SECONDS'
COMMAND_HEARTBEAT_SECONDS_DEFAULT = 20.0
COMMAND_TIMEOUT_SECONDS_ENV = 'DI_EFFECT_COMMAND_TIMEOUT_SECONDS'
COMMAND_TIMEOUT_SECONDS_DEFAULT = 0.0
COMMAND_TIMEOUT_EXIT_CODE = 124

EVIDENCE_DIR_OPTION = typer.Option(
    None,
    '--evidence-dir',
    help='Write evidence logs to a specific directory.',
)

EVIDENCE_TAG_OPTION = typer.Option(
    None,
    '--evidence-tag',
    help='Write evidence logs to var/evidence/<tag>.',
)

# ============================================================================
# Public API
# ============================================================================


def validate_evidence_options(evidence_dir: Optional[str], evidence_tag: Optional[str]) -> None:
    """Validate that evidence directory options do not conflict.

    Args:
        evidence_dir (Optional[str]): Explicit evidence directory.
        evidence_tag (Optional[str]): Evidence tag for var/evidence/<tag>.

    Raises:
        typer.BadParameter: If both evidence options are provided.
    """
    if evidence_dir and evidence_tag:
        raise typer.BadParameter('--evidence-dir and --evidence-tag are mutually exclusive')


def resolve_evidence_dir(
    root: Path,
    evidence_dir: Optional[str],
    evidence_tag: Optional[str],
) -> Optional[Path]:
    """Resolve the evidence directory from args or environment.

    Args:
        root (Path): Repository root.
        evidence_dir (Optional[str]): Explicit evidence directory.
        evidence_tag (Optional[str]): Evidence tag for var/evidence/<tag>.

    Returns:
        Optional[Path]: Resolved evidence directory path.
    """
    if evidence_tag:
        return resolve_repo_evidence_dir(root) / evidence_tag
    env_dir = os.environ.get(EVIDENCE_DIR_ENV)
    env_log = os.environ.get(EVIDENCE_LOG_ENV)
    raw_path = evidence_dir or env_dir or env_log
    if not raw_path:
        return None
    path = Path(raw_path)
    if not path.is_absolute():
        path = root / path
    return path if (evidence_dir or env_dir) else path.parent


def assumptions_path(evidence_dir: Optional[Path]) -> Optional[Path]:
    """Return the assumptions file path under the evidence directory.

    Args:
        evidence_dir (Optional[Path]): Evidence directory root.

    Returns:
        Optional[Path]: Path to the assumptions JSON file.
    """
    if not evidence_dir:
        return None
    return evidence_dir / 'assumptions.json'


def load_assumptions(path: Path) -> list:
    """Load recorded assumptions from disk.

    Args:
        path (Path): Assumptions JSON file path.

    Returns:
        list: List of recorded assumption entries.
    """
    if not path.exists():
        return []
    try:
        payload = load_json_document(path)
    except (OSError, UnicodeDecodeError, ValueError):
        return []
    return payload if isinstance(payload, list) else []


def record_assumption(
    evidence_dir: Optional[Path],
    *,
    context: str,
    decision: str,
    alternatives: Optional[Sequence[str]] = None,
    reason: str = '',
    revisit: bool = False,
) -> None:
    """Append an assumption record to the evidence log.

    Args:
        evidence_dir (Optional[Path]): Evidence directory root.
        context (str): Context description.
        decision (str): Decision summary.
        alternatives (Optional[Sequence[str]]): Alternative options considered.
        reason (str): Reason for the decision.
        revisit (bool): Whether the decision should be revisited.
    """
    path = assumptions_path(evidence_dir)
    if not path:
        return
    assumptions = load_assumptions(path)
    recorded_at = _utc_now()
    entry = {
        'id': '{0}-auto-{1}'.format(recorded_at, len(assumptions) + 1),
        'timestamp': recorded_at,
        'context': context,
        'decision': decision,
        'alternatives': list(alternatives or []),
        'reason': reason,
        'revisit': revisit,
    }
    assumptions.append(entry)
    write_json_document(path, assumptions, ensure_parent=True, sort_keys=True)


def update_latest_index(root: Path, name: str, entry: Mapping[str, object]) -> None:
    """Update the latest evidence index with a named entry.

    Args:
        root (Path): Repository root.
        name (str): Entry name.
        entry (Mapping[str, object]): Entry payload.
    """
    latest_path = resolve_repo_evidence_dir(root) / 'latest.json'
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, object] = {'updated_at': _utc_now(), 'entries': {}}
    if latest_path.exists():
        try:
            payload = cast(Dict[str, object], load_json_mapping(latest_path))
        except (OSError, TypeError, UnicodeDecodeError, ValueError):
            payload = {'updated_at': _utc_now(), 'entries': {}}
    entries_raw = payload.get('entries')
    if not isinstance(entries_raw, dict):
        entries: Dict[str, Any] = {}
    else:
        entries = cast(Dict[str, Any], entries_raw)
    entries[name] = _safe_json(entry)
    payload['entries'] = entries
    payload['updated_at'] = _utc_now()
    write_json_mapping(latest_path, payload, ensure_parent=True, sort_keys=True)


class EvidenceSession:
    """Evidence logger for script runs."""

    def __init__(
        self,
        *,
        root: Path,
        evidence_dir: Optional[Path],
        log_name: str,
        command: Optional[Sequence[str]] = None,
        metadata: Optional[Mapping[str, object]] = None,
        evidence_tag: Optional[str] = None,
    ) -> None:
        """Initialize the evidence session.

        Args:
            root (Path): Repository root.
            evidence_dir (Optional[Path]): Evidence directory path.
            log_name (str): Evidence log filename.
            command (Optional[Sequence[str]]): Command override.
            metadata (Optional[Mapping[str, object]]): Metadata payload.
            evidence_tag (Optional[str]): Evidence tag for this session.
        """
        self._root = root
        self._evidence_dir = evidence_dir
        self._log_name = log_name
        self._log_handle: Optional[TextIO] = None
        self._manifest_path: Optional[Path] = None
        self._manifest: Dict[str, object] = {}
        self._started_at = _utc_now()
        self._evidence_tag = evidence_tag
        self._agent_id = str(
            (metadata or {}).get('responsible_agent_id')
            or os.environ.get('DI_EFFECT_AGENT_ID')
            or ''
        ).strip()
        self._governance_stage = str(
            (metadata or {}).get('governance_stage')
            or os.environ.get('DI_EFFECT_GOVERNANCE_STAGE')
            or 'operation'
        ).strip()
        self._claim_ids = list(cast(Iterable[Any], (metadata or {}).get('claim_ids') or []))

        if evidence_dir is None:
            return
        os.environ[EVIDENCE_DIR_ENV] = str(evidence_dir)
        os.environ[EVIDENCE_LOG_ENV] = str(evidence_dir / log_name)
        evidence_dir.mkdir(parents=True, exist_ok=True)
        self._manifest_path = evidence_dir / 'manifest.json'
        self._log_handle = cast(
            TextIO,
            open_text(
                evidence_dir / log_name,
                mode='w',
                encoding='utf-8',
                newline='\n',
            ),
        )
        self._manifest = {
            'started_at': self._started_at,
            'command': list(command) if command else list(sys.argv),
            'tool': _safe_json((metadata or {}).get('tool')) if metadata else None,
            'metadata': _safe_json(metadata or {}),
            'git_sha': git_head_sha(root),
            'python': sys.version.split()[0],
            'platform': platform.platform(),
            'cwd': str(root),
            'tag': evidence_tag,
            'log': log_name,
        }
        self.write(f'started_at={self._started_at}')
        if evidence_tag:
            self.write(f'evidence_tag={evidence_tag}')
        self._pulse()
        self._write_manifest(status='running')

    @property
    def evidence_dir(self) -> Optional[Path]:
        """Return the evidence directory for this session."""
        return self._evidence_dir

    @property
    def log_handle(self) -> Optional[TextIO]:
        """Return the open log handle if evidence logging is enabled."""
        return self._log_handle

    def write(self, message: str) -> None:
        """Write a message to the evidence log.

        Args:
            message (str): Message to write.
        """
        if not self._log_handle:
            return
        self._log_handle.write(message + '\n')
        self._log_handle.flush()

    def emit(self, message: str) -> None:
        """Emit a message to stdout and the evidence log.

        Args:
            message (str): Message to emit.
        """
        emit_line(message, flush=True)
        self.write(message)
        if self._agent_id:
            emit_telemetry_event(
                agent_id=self._agent_id,
                level='INFO',
                category='evidence',
                message=message,
                root=self._root,
            )

    def run_command(
        self,
        command: Sequence[str],
        *,
        env: Optional[Mapping[str, str]] = None,
        cwd: Optional[Path] = None,
    ) -> int:
        """Run a command and capture its output in the evidence log.

        Args:
            command (Sequence[str]): Command arguments.
            env (Optional[Mapping[str, str]]): Environment overrides.
            cwd (Optional[Path]): Working directory override.

        Returns:
            int: Exit code.

        Raises:
            RuntimeError: When stdout capture is unavailable for the evidence log.
        """
        env_dict = dict(env) if env is not None else None
        proc = subprocess.Popen(  # noqa: S603
            list(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors=EXTERNAL_TEXT_ERRORS,
            env=env_dict,
            cwd=str(cwd) if cwd else None,
            bufsize=1,
        )
        stdout = proc.stdout
        if stdout is None:
            raise RuntimeError('Expected stdout pipe for evidence logging')
        output_queue, reader = _start_output_reader(stdout)
        preview, heartbeat_seconds, timeout_seconds = _command_controls(command)
        return _drain_command_output(
            proc,
            output_queue=output_queue,
            reader=reader,
            log_handle=self._log_handle,
            preview=preview,
            heartbeat_seconds=heartbeat_seconds,
            timeout_seconds=timeout_seconds,
            pulse_callback=self._pulse,
        )

    def record_latest(self, name: str, *, extra: Optional[Mapping[str, object]] = None) -> None:
        """Record the latest evidence entry in the shared index.

        Args:
            name (str): Entry name.
            extra (Optional[Mapping[str, object]]): Additional metadata.
        """
        if not self._evidence_dir:
            return
        entry: Dict[str, object] = {
            'tag': self._evidence_tag,
            'path': _relative_to_root(self._root, self._evidence_dir),
            'log': self._log_name,
            'manifest': _relative_to_root(self._root, self._manifest_path)
            if self._manifest_path
            else None,
        }
        if extra:
            normalized = _safe_json(extra)
            if isinstance(normalized, dict):
                entry.update(cast(Dict[str, Any], normalized))
            else:
                entry['extra'] = normalized
        update_latest_index(self._root, name, entry)

    def _pulse(self) -> None:
        """Emit one standardized agent heartbeat pulse if agent identity is available."""
        if self._agent_id:
            emit_agent_pulse(
                agent_id=self._agent_id,
                stage=self._governance_stage,
                claim_ids=self._claim_ids,
                root=self._root,
            )

    def close(self, *, status: str, exit_code: Optional[int] = None) -> None:
        """Close the evidence session and finalize the manifest.

        Args:
            status (str): Final session status.
            exit_code (Optional[int]): Optional exit code.
        """
        if not self._log_handle:
            return
        finished_at = _utc_now()
        self.write(f'finished_at={finished_at}')
        self._write_manifest(status=status, finished_at=finished_at, exit_code=exit_code)
        self._log_handle.close()

    def _write_manifest(
        self,
        *,
        status: str,
        finished_at: Optional[str] = None,
        exit_code: Optional[int] = None,
    ) -> None:
        """Write the session manifest.

        Args:
            status (str): Manifest status.
            finished_at (Optional[str]): Finished timestamp.
            exit_code (Optional[int]): Exit code.
        """
        if not self._manifest_path:
            return
        manifest = dict(self._manifest)
        manifest['status'] = status
        if finished_at is not None:
            manifest['finished_at'] = finished_at
        if exit_code is not None:
            manifest['exit_code'] = exit_code
        write_json_document(
            self._manifest_path,
            manifest,
            indent=2,
            sort_keys=True,
            ensure_ascii=True,
            encoding='utf-8',
        )

    @classmethod
    def from_args(
        cls,
        *,
        root: Path,
        args: Any,
        log_name: str,
        command: Optional[Sequence[str]] = None,
        metadata: Optional[Mapping[str, object]] = None,
    ) -> 'EvidenceSession':
        """Create an evidence session from CLI args.

        Args:
            root (Path): Repository root.
            args (Any): Parsed CLI args with evidence options.
            log_name (str): Evidence log filename.
            command (Optional[Sequence[str]]): Command override.
            metadata (Optional[Mapping[str, object]]): Metadata payload.

        Returns:
            EvidenceSession: Configured evidence session.
        """
        evidence_dir = resolve_evidence_dir(root, args.evidence_dir, args.evidence_tag)
        return cls(
            root=root,
            evidence_dir=evidence_dir,
            log_name=log_name,
            command=command,
            metadata=metadata,
            evidence_tag=args.evidence_tag,
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _utc_now() -> str:
    """Return the current UTC timestamp.

    Returns:
        str: UTC timestamp string.
    """
    return utc_now()


def _env_float(name: str, *, default: float, minimum: float = 0.0) -> float:
    """Return a normalized float value from one environment variable.

    Args:
        name (str): Environment variable name.
        default (float): Fallback value when the variable is unset or invalid.
        minimum (float): Minimum accepted value.

    Returns:
        float: Normalized float value bounded by ``minimum``.
    """
    raw = str(os.environ.get(name, '') or '').strip()
    try:
        value = float(raw)
    except (TypeError, ValueError):
        value = float(default)
    return value if value >= minimum else minimum


def _command_preview(command: Sequence[str], *, max_parts: int = 6) -> str:
    """Return a short display string for one command.

    Args:
        command (Sequence[str]): Command parts to render.
        max_parts (int): Maximum number of parts to include before truncation.

    Returns:
        str: Human-readable preview string.
    """
    parts = [str(part) for part in command]
    if len(parts) <= max_parts:
        return ' '.join(parts)
    return '{0} ...'.format(' '.join(parts[:max_parts]))


def _command_controls(command: Sequence[str]) -> Tuple[str, float, float]:
    """Return preview and liveness controls for one command.

    Args:
        command (Sequence[str]): Command parts to inspect.

    Returns:
        Tuple[str, float, float]: Preview, heartbeat seconds, and timeout seconds.
    """
    preview = _command_preview(command)
    heartbeat_seconds = _env_float(
        COMMAND_HEARTBEAT_SECONDS_ENV,
        default=COMMAND_HEARTBEAT_SECONDS_DEFAULT,
        minimum=0.0,
    )
    timeout_seconds = _env_float(
        COMMAND_TIMEOUT_SECONDS_ENV,
        default=COMMAND_TIMEOUT_SECONDS_DEFAULT,
        minimum=0.0,
    )
    return preview, heartbeat_seconds, timeout_seconds


def _start_output_reader(
    stdout: IO[str],
) -> Tuple['queue.Queue[Optional[str]]', threading.Thread]:
    """Start a background reader for one subprocess stdout pipe.

    Args:
        stdout (IO[str]): Subprocess stdout stream.

    Returns:
        Tuple[queue.Queue[Optional[str]], threading.Thread]: Output queue and reader thread.
    """
    output_queue: 'queue.Queue[Optional[str]]' = queue.Queue()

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
    """Emit one command liveness message to stdout or stderr and the log.

    Args:
        message (str): Message to emit.
        log_handle (Optional[TextIO]): Optional evidence log handle.
        file (Optional[TextIO]): Optional output stream override.
    """
    emit_line(message, file=file)
    if not log_handle:
        return
    log_handle.write(message + '\n')
    log_handle.flush()


def _terminate_process(proc: subprocess.Popen) -> None:
    """Terminate one subprocess with a bounded kill fallback.

    Args:
        proc (subprocess.Popen): Running subprocess.
    """
    proc.terminate()
    try:
        proc.wait(timeout=5.0)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5.0)


def _handle_idle_process(
    proc: subprocess.Popen,
    *,
    reader: threading.Thread,
    log_handle: Optional[TextIO],
    preview: str,
    started: float,
    last_output: float,
    last_heartbeat: float,
    heartbeat_seconds: float,
    timeout_seconds: float,
    pulse_callback: Optional[Callable[[], None]] = None,
) -> Tuple[Optional[int], float]:
    """Handle one idle poll interval for a running subprocess.

    Args:
        proc (subprocess.Popen): Running subprocess.
        reader (threading.Thread): Background output reader thread.
        log_handle (Optional[TextIO]): Optional evidence log handle.
        preview (str): Human-readable command preview.
        started (float): Command start timestamp from ``time.monotonic``.
        last_output (float): Timestamp of the last observed output line.
        last_heartbeat (float): Timestamp of the last emitted heartbeat.
        heartbeat_seconds (float): Idle interval before heartbeats are emitted.
        timeout_seconds (float): Maximum allowed runtime before forced termination.
        pulse_callback (Optional[Callable[[], None]]): Optional pulse emission callback.

    Returns:
        Tuple[Optional[int], float]: Optional timeout exit code and updated heartbeat timestamp.
    """
    now = time.monotonic()
    elapsed = now - started
    if timeout_seconds > 0 and elapsed >= timeout_seconds:
        _emit_command_log(
            'ERROR: Command timed out after {0:.1f}s: {1}'.format(elapsed, preview),
            log_handle=log_handle,
            file=sys.stderr,
        )
        _terminate_process(proc)
        reader.join(timeout=1.0)
        return COMMAND_TIMEOUT_EXIT_CODE, last_heartbeat
    if (
        heartbeat_seconds > 0
        and (now - last_output) >= heartbeat_seconds
        and (now - last_heartbeat) >= heartbeat_seconds
    ):
        _emit_command_log(
            'Command still running after {0:.1f}s: {1}'.format(elapsed, preview),
            log_handle=log_handle,
        )
        if pulse_callback:
            pulse_callback()
        return None, now
    return None, last_heartbeat


def _drain_command_output(
    proc: subprocess.Popen,
    *,
    output_queue: 'queue.Queue[Optional[str]]',
    reader: threading.Thread,
    log_handle: Optional[TextIO],
    preview: str,
    heartbeat_seconds: float,
    timeout_seconds: float,
    pulse_callback: Optional[Callable[[], None]] = None,
) -> int:
    """Drain subprocess output while enforcing liveness reporting.

    Args:
        proc (subprocess.Popen): Running subprocess.
        output_queue (queue.Queue[Optional[str]]): Queue populated by the reader thread.
        reader (threading.Thread): Background output reader thread.
        log_handle (Optional[TextIO]): Optional evidence log handle.
        preview (str): Human-readable command preview.
        heartbeat_seconds (float): Idle interval before heartbeats are emitted.
        timeout_seconds (float): Maximum allowed runtime before forced termination.
        pulse_callback (Optional[Callable[[], None]]): Optional pulse emission callback.

    Returns:
        int: Command exit code.
    """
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
                proc,
                reader=reader,
                log_handle=log_handle,
                preview=preview,
                started=started,
                last_output=last_output,
                last_heartbeat=last_heartbeat,
                heartbeat_seconds=heartbeat_seconds,
                timeout_seconds=timeout_seconds,
                pulse_callback=pulse_callback,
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
    """Return the output-queue poll timeout for command liveness checks.

    Args:
        heartbeat_seconds (float): Heartbeat interval in seconds.
        timeout_seconds (float): Global command timeout in seconds.

    Returns:
        float: Polling timeout in seconds.
    """
    intervals = [0.5]
    if heartbeat_seconds > 0:
        intervals.append(max(heartbeat_seconds / 2.0, 0.01))
    if timeout_seconds > 0:
        intervals.append(max(timeout_seconds / 4.0, 0.01))
    return min(intervals)


def _safe_json(value: object) -> object:
    """Coerce a value into JSON-serializable form.

    Args:
        value (object): Value to normalize.

    Returns:
        object: JSON-serializable value.
    """
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Mapping):
        return {str(key): _safe_json(val) for key, val in value.items()}
    if isinstance(value, Iterable) and not isinstance(value, (bytes, bytearray)):
        return [_safe_json(item) for item in value]
    return str(value)


def _relative_to_root(root: Path, path: Path) -> str:
    """Return a path relative to the repo root.

    Args:
        root (Path): Repository root.
        path (Path): Target path.

    Returns:
        str: Relative path when possible.
    """
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)
