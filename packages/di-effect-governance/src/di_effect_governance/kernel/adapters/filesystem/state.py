"""Filesystem state scanner adapter.

Responsibility: write bounded read-only filesystem state snapshots for observe/advise governance
runtime runs.
Usage: inject ``FilesystemStateScanner`` into ``GovernanceRuntimeAdapters.state_scanner``.
Boundary: read-only filesystem metadata and digest snapshots only; no mutation or proof execution.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.plans import TransitionPlan

from .io import path_ref
from .io import resolve_path
from .io import safe_filename_token
from .io import target_dir
from .io import write_json

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_SCAN_MAX_FILES = 64
STATE_SNAPSHOT_SCHEMA_VERSION = 'di-effect.governance.filesystem.state.v1'

# ============================================================================
# Public API
# ============================================================================


@frozen
class FilesystemStateScanner:
    """Write a bounded read-only filesystem state snapshot for one transition plan."""

    root: object
    sink_ref: str = 'var/evidence/state'
    source_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    max_files: int = DEFAULT_SCAN_MAX_FILES

    def scan_state(self, plan: TransitionPlan) -> str:
        """Scan selected plan source refs and return a snapshot path ref."""
        output_dir = target_dir(self.root, self.sink_ref)
        output_dir.mkdir(parents=True, exist_ok=True)
        payload = state_snapshot_payload(
            self.root,
            plan,
            source_refs=self.source_refs,
            max_files=self.max_files,
        )
        output_path = output_dir / '{}.json'.format(safe_filename_token(plan.plan_id))
        write_json(output_path, payload)
        return str(output_path)


def state_snapshot_payload(
    root: object,
    plan: TransitionPlan,
    *,
    source_refs: Tuple[str, ...],
    max_files: int,
) -> Mapping[str, object]:
    """Return one bounded filesystem state snapshot payload."""
    refs = source_refs or plan_source_refs(plan)
    files = []
    omitted = 0
    for ref in refs:
        for candidate in iter_scan_files(root, ref, max_files=max_files - len(files)):
            if len(files) >= max_files:
                omitted += 1
                break
            files.append(file_state(root, candidate))
    return {
        'schema_version': STATE_SNAPSHOT_SCHEMA_VERSION,
        'plan_id': plan.plan_id,
        'mode': plan.mode,
        'profile_id': plan.profile_id,
        'pack_id': plan.pack_id,
        'source_refs': list(refs),
        'max_files': max_files,
        'file_count': len(files),
        'omitted_files': omitted,
        'files': files,
    }


def plan_source_refs(plan: TransitionPlan) -> Tuple[str, ...]:
    """Return source refs selected from plan artifacts or owner surfaces."""
    refs = []
    for artifact in plan.artifacts:
        refs.extend(artifact.source_refs)
    if refs:
        return tuple(refs)
    contract = plan.transition_contract.to_dict()
    return normalize_transition_runtime_tokens(contract.get('owner_surfaces'))


def iter_scan_files(root: object, ref: str, *, max_files: int) -> Tuple[Path, ...]:
    """Return bounded file paths for one source ref."""
    if max_files <= 0:
        return ()
    path = resolve_path(root, ref)
    if path.is_file():
        return (path,)
    if not path.is_dir():
        return ()
    files = []
    for candidate in sorted(path.rglob('*')):
        if len(files) >= max_files:
            break
        if candidate.is_file():
            files.append(candidate)
    return tuple(files)


def file_state(root: object, path: Path) -> Mapping[str, object]:
    """Return metadata and digest for one file."""
    return {
        'path': path_ref(root, path),
        'size': path.stat().st_size,
        'sha256': sha256(path),
    }


def sha256(path: Path) -> str:
    """Return the SHA-256 digest for one file."""
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()
