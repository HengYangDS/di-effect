"""Shared evidence helpers for repo scripts."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import platform
import subprocess
import sys
from datetime import datetime
from datetime import timezone
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO

from scripts._shared._cli import EVIDENCE_DIR_ENV
from scripts._shared._cli import EVIDENCE_LOG_ENV
from scripts._shared._logging import emit_line
from scripts._shared._text_io import read_text
from scripts._shared._text_io import write_text
from scripts._shared._typer import typer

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
# CLI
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
    if evidence_dir and evidence_tag:
        raise typer.BadParameter('--evidence-dir and --evidence-tag are mutually exclusive')


def resolve_evidence_dir(
    root: Path,
    evidence_dir: Optional[str],
    evidence_tag: Optional[str],
) -> Optional[Path]:
    if evidence_tag:
        return root / 'var' / 'evidence' / evidence_tag
    if evidence_dir:
        path = Path(evidence_dir)
        if not path.is_absolute():
            path = root / path
        return path
    return None


def assumptions_path(evidence_dir: Optional[Path]) -> Optional[Path]:
    if not evidence_dir:
        return None
    return evidence_dir / 'assumptions.json'


def load_assumptions(path: Path) -> list:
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
    latest_path = root / 'var' / 'evidence' / 'latest.json'
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {'updated_at': _utc_now(), 'entries': {}}
    if latest_path.exists():
        try:
            payload = json.loads(read_text(latest_path, encoding='utf-8'))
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
            'git_sha': _git_sha(root),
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
        return self._evidence_dir

    @property
    def log_handle(self) -> Optional[TextIO]:
        return self._log_handle

    def write(self, message: str) -> None:
        if not self._log_handle:
            return
        self._log_handle.write(message + '\n')
        self._log_handle.flush()

    def emit(self, message: str) -> None:
        emit_line(message, flush=True)
        self.write(message)

    def run_command(
        self,
        command: Sequence[str],
        *,
        env: Optional[Mapping[str, str]] = None,
        cwd: Optional[Path] = None,
    ) -> int:
        if not self._log_handle:
            result = subprocess.run(command, check=False, env=env, cwd=str(cwd) if cwd else None)
            return result.returncode
        proc = subprocess.Popen(
            list(command),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            encoding='utf-8',
            errors='replace',
            env=env,
            cwd=str(cwd) if cwd else None,
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            self._log_handle.write(line)
            self._log_handle.flush()
            sys.stdout.write(line)
            sys.stdout.flush()
        return proc.wait()

    def record_latest(self, name: str, *, extra: Optional[Mapping[str, object]] = None) -> None:
        if not self._evidence_dir:
            return
        entry = {
            'tag': self._evidence_tag,
            'path': _relative_to_root(self._root, self._evidence_dir),
            'log': self._log_name,
            'manifest': _relative_to_root(self._root, self._manifest_path)
            if self._manifest_path
            else None,
        }
        if extra:
            entry.update(_safe_json(extra))
        update_latest_index(self._root, name, entry)

    def close(self, *, status: str, exit_code: Optional[int] = None) -> None:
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
        """Write manifest."""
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
        args,
        log_name: str,
        command: Optional[Sequence[str]] = None,
        metadata: Optional[Mapping[str, object]] = None,
    ) -> 'EvidenceSession':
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
# Helpers
# ============================================================================


def _utc_now() -> str:
    """Return utc now."""
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _git_sha(root: Path) -> Optional[str]:
    """Return git sha."""
    try:
        result = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            cwd=str(root),
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _safe_json(value: object) -> object:
    """Return safe JSON."""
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
    """Return relative to root."""
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)
