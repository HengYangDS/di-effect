"""Filesystem evidence-publisher adapter.

Responsibility: write governance runtime evidence bundles as local JSON documents.
Usage: inject ``FilesystemEvidencePublisher`` into ``GovernanceRuntimeAdapters.evidence_publisher``.
Boundary: local evidence bundle writing only; no scanning, proof execution, Chronicle publishing,
projection publishing, mutation, or rollback behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_contracts.repo.transitions.runtime.evidence import EvidenceBundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_text,
)
from di_effect_foundation.runtime.attrs import frozen

from .io import safe_filename_token
from .io import target_dir
from .io import write_json

# ============================================================================
# Types and Constants
# ============================================================================

EVIDENCE_BUNDLE_SCHEMA_VERSION = 'di-effect.governance.filesystem.evidence-bundle.v1'

# ============================================================================
# Public API
# ============================================================================


@frozen
class FilesystemEvidencePublisher:
    """Publish evidence bundles as local JSON files."""

    root: str | Path
    sink_ref: str = 'var/evidence'

    def publish_evidence(self, evidence_bundle: EvidenceBundle) -> str:
        """Write one evidence bundle JSON document and return its path ref."""
        output_dir = target_dir(self.root, self.sink_ref)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / evidence_filename(evidence_bundle.bundle_id)
        write_json(output_path, evidence_payload(evidence_bundle))
        return str(output_path)


def evidence_filename(bundle_id: str) -> str:
    """Return the filename for one evidence bundle."""
    token = normalize_transition_runtime_text(bundle_id) or 'evidence'
    return f'{safe_filename_token(token)}.json'


def evidence_payload(evidence_bundle: EvidenceBundle) -> Mapping[str, object]:
    """Return one serializable evidence-bundle payload."""
    return {
        'schema_version': EVIDENCE_BUNDLE_SCHEMA_VERSION,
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
