"""Evidence logging helpers for repo scripts.

Responsibility: Capture evidence metadata and write run artifacts.
Usage: Use EvidenceSession or record_assumption in tooling scripts.
Boundary: Local filesystem writes only; no external network access.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import cast

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.logging.formatting import utc_now
from di_effect_tooling.cli.output import emit_line
from di_effect_tooling.cli.runtime import EVIDENCE_DIR_ENV
from di_effect_tooling.cli.runtime import EVIDENCE_LOG_ENV
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.git.commands import git_head_sha
from di_effect_tooling.process.commands import run_command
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
    if evidence_dir:
        path = Path(evidence_dir)
        if not path.is_absolute():
            path = root / path
        return path
    env_dir = os.environ.get(EVIDENCE_DIR_ENV)
    if env_dir:
        path = Path(env_dir)
        if not path.is_absolute():
            path = root / path
        return path
    env_log = os.environ.get(EVIDENCE_LOG_ENV)
    if env_log:
        path = Path(env_log)
        if not path.is_absolute():
            path = root / path
        return path.parent
    return None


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
        payload = json.loads(read_text(path, encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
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
    entry = {
        'id': '{0}-auto-{1}'.format(_utc_now(), len(assumptions) + 1),
        'context': context,
        'decision': decision,
        'alternatives': list(alternatives or []),
        'reason': reason,
        'revisit': revisit,
    }
    assumptions.append(entry)
    with path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(assumptions, indent=2, sort_keys=True, ensure_ascii=True) + '\n')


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
            loaded = json.loads(read_text(latest_path, encoding='utf-8'))
            if isinstance(loaded, dict):
                payload = cast(Dict[str, object], loaded)
        except (OSError, json.JSONDecodeError):
            payload = {'updated_at': _utc_now(), 'entries': {}}
    entries = payload.get('entries')
    if not isinstance(entries, dict):
        entries = {}
    entries[name] = _safe_json(entry)
    payload['entries'] = entries
    payload['updated_at'] = _utc_now()
    with latest_path.open('w', encoding='utf-8', newline='\n') as handle:
        handle.write(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True) + '\n')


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
        if evidence_dir is None:
            return
        os.environ[EVIDENCE_DIR_ENV] = str(evidence_dir)
        os.environ[EVIDENCE_LOG_ENV] = str(evidence_dir / log_name)
        evidence_dir.mkdir(parents=True, exist_ok=True)
        self._manifest_path = evidence_dir / 'manifest.json'
        self._log_handle = (evidence_dir / log_name).open('w', encoding='utf-8', newline='\n')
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
        if not self._log_handle:
            env_dict = dict(env) if env is not None else None
            result = run_command(command, env=env_dict, cwd=cwd)
            return result.returncode
        proc = subprocess.Popen(  # noqa: S603
            list(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace',
            env=env,
            cwd=str(cwd) if cwd else None,
        )
        stdout = proc.stdout
        if stdout is None:
            raise RuntimeError('Expected stdout pipe for evidence logging')
        for line in stdout:
            self._log_handle.write(line)
            self._log_handle.flush()
            sys.stdout.write(line)
            sys.stdout.flush()
        return proc.wait()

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
                entry.update(normalized)
            else:
                entry['extra'] = normalized
        update_latest_index(self._root, name, entry)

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

        Notes:
            Private helper.
        """
        if not self._manifest_path:
            return
        manifest = dict(self._manifest)
        manifest['status'] = status
        if finished_at is not None:
            manifest['finished_at'] = finished_at
        if exit_code is not None:
            manifest['exit_code'] = exit_code
        write_text(
            self._manifest_path,
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=True) + '\n',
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

    Notes:
        Private helper.
    """
    return utc_now()


def _safe_json(value: object) -> object:
    """Coerce a value into JSON-serializable form.

    Args:
        value (object): Value to normalize.

    Returns:
        object: JSON-serializable value.

    Notes:
        Private helper.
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

    Notes:
        Private helper.
    """
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)
