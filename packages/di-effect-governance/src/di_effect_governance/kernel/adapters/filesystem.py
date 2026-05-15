"""Filesystem governance runtime adapters.

Responsibility: provide explicit local filesystem adapter implementations for governance runtime
evidence publication.
Usage: inject ``FilesystemEvidencePublisher`` into ``GovernanceRuntimeAdapters`` when local JSON
evidence persistence is desired.
Boundary: local evidence bundle writing only; no scanning, proof execution, Chronicle publishing,
projection publishing, mutation, or rollback behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Mapping

from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class FilesystemEvidencePublisher:
    """Publish evidence bundles as local JSON files."""

    root: object
    sink_ref: str = 'var/evidence'

    def publish_evidence(self, evidence_bundle: EvidenceBundle) -> str:
        """Write one evidence bundle JSON document and return its path ref."""
        target_dir = _target_dir(self.root, self.sink_ref)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / _evidence_filename(evidence_bundle.bundle_id)
        with target_path.open('w', encoding='utf-8') as handle:
            json.dump(_evidence_payload(evidence_bundle), handle, indent=2, sort_keys=True)
            handle.write('\n')
        return str(target_path)


# ============================================================================
# Private Helpers
# ============================================================================


def _target_dir(root: object, sink_ref: str) -> Path:
    sink_path = Path(normalize_transition_runtime_text(sink_ref) or 'var/evidence')
    if sink_path.is_absolute():
        return sink_path
    return Path(root) / sink_path


def _evidence_filename(bundle_id: str) -> str:
    token = normalize_transition_runtime_text(bundle_id) or 'evidence'
    return '{}.json'.format(_safe_filename_token(token))


def _safe_filename_token(value: str) -> str:
    chars = []
    for char in value:
        if char.isalnum() or char in ('-', '_', '.'):
            chars.append(char)
        else:
            chars.append('_')
    return ''.join(chars) or 'evidence'


def _evidence_payload(evidence_bundle: EvidenceBundle) -> Mapping[str, object]:
    return {
        'bundle_id': evidence_bundle.bundle_id,
        'transition_id': evidence_bundle.transition_id,
        'status': evidence_bundle.status,
        'proof_set_ids': list(evidence_bundle.proof_set_ids),
        'artifact_refs': list(evidence_bundle.artifact_refs),
        'evidence_refs': list(evidence_bundle.evidence_refs),
        'replay_commands': list(evidence_bundle.replay_commands),
        'summary': evidence_bundle.summary,
        'metadata': evidence_bundle.metadata.to_dict(),
    }
