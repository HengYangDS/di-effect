"""Filesystem projection-publisher adapter.

Responsibility: write compact governance transition outcome projections as local JSON documents.
Usage: inject ``FilesystemProjectionPublisher`` into
``GovernanceRuntimeAdapters.projection_publisher``.
Boundary: local projection JSON writing only; no provider publishing, mutation, or rollback.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_foundation.runtime.attrs import frozen

from .io import safe_filename_token
from .io import target_dir
from .io import write_json

# ============================================================================
# Types and Constants
# ============================================================================

OUTCOME_PROJECTION_SCHEMA_VERSION = 'di-effect.governance.filesystem.outcome-projection.v1'

# ============================================================================
# Public API
# ============================================================================


@frozen
class FilesystemProjectionPublisher:
    """Publish compact transition outcome projections as local JSON files."""

    root: str | Path
    sink_ref: str = 'var/projections/governance'

    def publish_projection(self, outcome: TransitionOutcome) -> str:
        """Write one compact outcome projection and return its path ref."""
        output_dir = target_dir(self.root, self.sink_ref)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f'{safe_filename_token(outcome.run.run_id)}.json'
        write_json(output_path, outcome_projection_payload(outcome))
        return str(output_path)


def outcome_projection_payload(outcome: TransitionOutcome) -> Mapping[str, object]:
    """Return one serializable compact outcome projection."""
    evidence = outcome.evidence_bundle
    return {
        'schema_version': OUTCOME_PROJECTION_SCHEMA_VERSION,
        'run_id': outcome.run.run_id,
        'plan_id': outcome.run.plan.plan_id,
        'status': outcome.status,
        'mode': outcome.run.plan.mode,
        'profile_id': outcome.run.plan.profile_id,
        'pack_id': outcome.run.plan.pack_id,
        'transition_contract': outcome.run.plan.transition_contract.to_dict(),
        'proof_set_ids': list(outcome.run.plan.proof_set_ids),
        'backend_refs': list(outcome.run.backend_refs),
        'evidence_bundle_id': evidence.bundle_id if evidence is not None else '',
        'evidence_refs': list(evidence.evidence_refs) if evidence is not None else [],
        'chronicle_event': outcome.chronicle_event.to_dict(),
        'metadata': outcome.metadata.to_dict(),
    }
