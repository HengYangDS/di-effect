"""Evidence session lifecycle for repo workflow execution.

Responsibility: capture evidence metadata, stream command output, and finalize run artifacts.
Usage: use ``EvidenceSession`` or ``finalize_evidence_run`` in package-owned workflow code.
Boundary: session lifecycle only; evidence-location and assumption records stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import platform
import sys
from collections.abc import Mapping as MappingABC
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import cast

import di_effect_tooling.process.control_plane_authority as control_plane_authority
import di_effect_tooling.process.control_plane_env as control_plane_env
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.io.text import open_text
from di_effect_stdlib.runtime.time import utc_now
from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.cli.runtime_support.entrypoint import EVIDENCE_DIR_ENV
from di_effect_tooling.cli.runtime_support.entrypoint import EVIDENCE_LOG_ENV
from di_effect_tooling.evidence._command_runtime import _run_logged_command
from di_effect_tooling.evidence.json_safe import safe_json
from di_effect_tooling.evidence.location import resolve_evidence_dir
from di_effect_tooling.git.commands.refs import git_head_branch
from di_effect_tooling.git.commands.refs import git_head_sha
from di_effect_tooling.repo.branch_promotion.policy import primary_integration_branch
from di_effect_tooling.repo.control_plane.runtime.coordination import emit_agent_pulse
from di_effect_tooling.repo.control_plane.runtime.telemetry import emit_telemetry_event
from di_effect_tooling.repo.paths.state.directories import (
    resolve_evidence_dir as resolve_repo_evidence_dir,
)
from di_effect_tooling.repo.runtime.paths.root import resolve_primary_checkout_root
from di_effect_tooling.repo.runtime.skill_activation.policy.authority import (
    load_activation_control_plane_facts,
)
from di_effect_tooling.repo.task_worktree.support.paths import same_path

# ============================================================================
# Types and Constants
# ============================================================================

COMMAND_HEARTBEAT_SECONDS_ENV = 'DI_EFFECT_COMMAND_HEARTBEAT_SECONDS'
COMMAND_HEARTBEAT_SECONDS_DEFAULT = 20.0
COMMAND_TIMEOUT_SECONDS_ENV = 'DI_EFFECT_COMMAND_TIMEOUT_SECONDS'
COMMAND_TIMEOUT_SECONDS_DEFAULT = 0.0
COMMAND_TIMEOUT_EXIT_CODE = 124

# ============================================================================
# Public API
# ============================================================================


def update_latest_index(root: Path, name: str, entry: Mapping[str, object]) -> None:
    """Update the latest evidence index with a named entry."""
    latest_path = resolve_repo_evidence_dir(root) / 'latest.json'
    latest_path.parent.mkdir(parents=True, exist_ok=True)
    payload: Dict[str, object] = {'updated_at': utc_now(), 'entries': {}}
    if latest_path.exists():
        try:
            payload = _string_key_mapping(load_json_mapping(latest_path))
        except (OSError, TypeError, UnicodeDecodeError, ValueError):
            payload = {'updated_at': utc_now(), 'entries': {}}
    entries = _string_key_mapping(payload.get('entries'))
    entries[name] = safe_json(entry)
    payload['entries'] = entries
    payload['updated_at'] = utc_now()
    write_json_mapping(latest_path, payload, ensure_parent=True, sort_keys=True)


def status_for_exit_code(exit_code: int) -> str:
    """Return the canonical evidence status for one process exit code."""
    return 'success' if int(exit_code) == 0 else 'failed'


def build_latest_outcome(
    exit_code: int,
    *,
    extra: Optional[Mapping[str, object]] = None,
) -> Dict[str, object]:
    """Return one normalized latest-entry payload for a completed run."""
    payload: Dict[str, object] = {}
    if extra:
        normalized = safe_json(extra)
        normalized_mapping = _string_key_mapping(normalized)
        if normalized_mapping:
            payload.update(normalized_mapping)
        else:
            payload['extra'] = normalized
    payload['status'] = status_for_exit_code(exit_code)
    payload['exit_code'] = int(exit_code)
    return payload


def finalize_evidence_run(
    evidence: 'EvidenceSession',
    name: str,
    *,
    exit_code: int,
    extra: Optional[Mapping[str, object]] = None,
) -> None:
    """Record one latest outcome entry and close the evidence session."""
    payload = build_latest_outcome(exit_code, extra=extra)
    evidence.record_latest(name, extra=payload)
    evidence.close(status=status_for_exit_code(exit_code), exit_code=exit_code)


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
        """Initialize the evidence session."""
        self._root = root
        self._evidence_dir = evidence_dir
        self._log_name = log_name
        self._log_handle: Optional[TextIO] = None
        self._manifest_path: Optional[Path] = None
        self._manifest: Dict[str, object] = {}
        self._started_at = utc_now()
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
        raw_subject_ids = (metadata or {}).get('subject_ids')
        if isinstance(raw_subject_ids, Sequence) and not isinstance(
            raw_subject_ids, (str, bytes, bytearray)
        ):
            self._subject_ids = [str(subject_id) for subject_id in raw_subject_ids]
        else:
            self._subject_ids = []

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
            'tool': safe_json((metadata or {}).get('tool')) if metadata else None,
            'metadata': safe_json(metadata or {}),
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
        """Write a message to the evidence log."""
        if not self._log_handle:
            return
        self._log_handle.write(message + '\n')
        self._log_handle.flush()

    def emit(self, message: str) -> None:
        """Emit a message to stdout and the evidence log."""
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
        """Run a command and capture its output in the evidence log."""
        return _run_logged_command(
            command,
            env=env,
            cwd=cwd,
            log_handle=self._log_handle,
            pulse_callback=self._pulse,
            heartbeat_env=COMMAND_HEARTBEAT_SECONDS_ENV,
            heartbeat_default=COMMAND_HEARTBEAT_SECONDS_DEFAULT,
            timeout_env=COMMAND_TIMEOUT_SECONDS_ENV,
            timeout_default=COMMAND_TIMEOUT_SECONDS_DEFAULT,
            timeout_exit_code=COMMAND_TIMEOUT_EXIT_CODE,
        )

    def record_latest(self, name: str, *, extra: Optional[Mapping[str, object]] = None) -> None:
        """Record the latest evidence entry in the shared index."""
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
            normalized = safe_json(extra)
            normalized_mapping = _string_key_mapping(normalized)
            if normalized_mapping:
                entry.update(normalized_mapping)
            else:
                entry['extra'] = normalized
        update_latest_index(self._root, name, entry)

    def _pulse(self) -> None:
        """Emit one standardized agent heartbeat pulse if agent identity is available."""
        if self._agent_id:
            emit_agent_pulse(
                agent_id=self._agent_id,
                stage=self._governance_stage,
                subject_ids=self._subject_ids,
                metadata=self._pulse_metadata(),
                root=self._root,
            )

    def _pulse_metadata(self) -> Dict[str, object]:
        """Return canonical pulse metadata for one evidence session."""
        checkout_root = self._root.resolve()
        primary_root = resolve_primary_checkout_root(checkout_root).resolve()
        metadata: Dict[str, object] = {
            'checkout_root': checkout_root.as_posix(),
            'checkout_branch': str(git_head_branch(checkout_root) or '').strip(),
            'checkout_kind': 'primary' if same_path(checkout_root, primary_root) else 'linked',
            'primary_root': primary_root.as_posix(),
            'primary_expected_branch': primary_integration_branch(),
        }
        provider = os.environ.get('AGENT_PROVIDER')
        if provider:
            metadata['provider'] = provider
        model = os.environ.get('AGENT_MODEL')
        if model:
            metadata['model'] = model
        capabilities = os.environ.get('AGENT_CAPABILITIES')
        if capabilities:
            metadata['capabilities'] = capabilities
        governance_manifest = control_plane_env.governance_facts_manifest_value()
        changed_scope_authority = control_plane_authority.canonical_changed_scope_authority(
            env=os.environ
        )
        if changed_scope_authority:
            metadata['changed_scope_authority'] = changed_scope_authority
        for key, token in (
            ('governance_facts_manifest', governance_manifest),
            ('active_skill_manifest', control_plane_env.active_skill_manifest_value()),
        ):
            if not token:
                continue
            candidate = Path(token)
            resolved = candidate if candidate.is_absolute() else (checkout_root / candidate)
            metadata[key] = resolved.resolve().as_posix()
        metadata.update(load_activation_control_plane_facts(checkout_root, env=os.environ))
        if self._subject_ids:
            metadata['active_subject_ids'] = list(self._subject_ids)
        return metadata

    def close(self, *, status: str, exit_code: Optional[int] = None) -> None:
        """Close the evidence session and finalize the manifest."""
        if not self._log_handle:
            return
        finished_at = utc_now()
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
        """Write the session manifest."""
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
        args: DynamicValue,
        log_name: str,
        command: Optional[Sequence[str]] = None,
        metadata: Optional[Mapping[str, object]] = None,
    ) -> 'EvidenceSession':
        """Create an evidence session from CLI args."""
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


def _relative_to_root(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _string_key_mapping(value: object) -> Dict[str, object]:
    if not isinstance(value, MappingABC):
        return {}
    return {str(key): item for key, item in value.items()}
