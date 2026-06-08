"""Agent-facing artifact envelope contracts.

Responsibility: define bounded artifact envelopes and source maps for terminal agent context.
Usage: import from workcell, membrane, proof-pack, and projection surfaces that need compact refs.
Boundary: value construction and validation only; no IO, provider execution, or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from typing import cast

from attrs import field
from attrs import frozen

from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Types and Constants
# ============================================================================

ARTIFACT_ENVELOPE_SCHEMA_VERSION = 'di-effect.artifact-envelope.v1'

# ============================================================================
# Public API
# ============================================================================


def normalize_artifact_envelope_text(value: object) -> str:
    """Return normalized artifact envelope text."""
    return str(value or '').strip()


def normalize_artifact_envelope_tokens(value: object) -> tuple[str, ...]:
    """Return normalized artifact envelope token refs."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token for token in (normalize_artifact_envelope_text(item) for item in raw_values) if token
    )


@frozen
class ArtifactSourceMap:
    """Source-to-derived refs for one bounded artifact envelope."""

    source_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    derived_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    source_digest: str = ''
    normalized_hash: str = ''
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize source-map text fields."""
        object.__setattr__(
            self,
            'source_digest',
            normalize_artifact_envelope_text(self.source_digest),
        )
        object.__setattr__(
            self,
            'normalized_hash',
            normalize_artifact_envelope_text(self.normalized_hash),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly source-map projection."""
        return {
            'source_refs': list(self.source_refs),
            'derived_refs': list(self.derived_refs),
            'source_digest': self.source_digest,
            'normalized_hash': self.normalized_hash,
            'metadata': self.metadata.to_dict(),
        }


@frozen
class ArtifactEnvelope:
    """Bounded refs for one agent-facing artifact."""

    envelope_id: str = ''
    artifact_kind: str = ''
    owner_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    subject_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    artifact_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    proof_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    evidence_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    chronicle_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_artifact_envelope_tokens,
    )
    token_budget_note: str = ''
    source_map: ArtifactSourceMap = field(factory=ArtifactSourceMap)
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize envelope text fields and derive an id when omitted."""
        source_map = _coerce_source_map(self.source_map)
        artifact_kind = normalize_artifact_envelope_text(self.artifact_kind).lower() or 'artifact'
        token_budget_note = normalize_artifact_envelope_text(self.token_budget_note)
        envelope_id = normalize_artifact_envelope_text(self.envelope_id)
        if not envelope_id:
            envelope_id = build_artifact_envelope_id(
                artifact_kind=artifact_kind,
                source_map=source_map,
            )
        object.__setattr__(self, 'envelope_id', envelope_id)
        object.__setattr__(self, 'artifact_kind', artifact_kind)
        object.__setattr__(self, 'token_budget_note', token_budget_note)
        object.__setattr__(self, 'source_map', source_map)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly envelope projection."""
        return {
            'schema_version': ARTIFACT_ENVELOPE_SCHEMA_VERSION,
            'envelope_id': self.envelope_id,
            'artifact_kind': self.artifact_kind,
            'owner_refs': list(self.owner_refs),
            'subject_refs': list(self.subject_refs),
            'artifact_refs': list(self.artifact_refs),
            'proof_refs': list(self.proof_refs),
            'evidence_refs': list(self.evidence_refs),
            'chronicle_refs': list(self.chronicle_refs),
            'token_budget_note': self.token_budget_note,
            'source_map': self.source_map.to_dict(),
            'metadata': self.metadata.to_dict(),
        }


def build_artifact_source_map(
    *,
    source_refs: object = None,
    derived_refs: object = None,
    source_digest: str = '',
    normalized_hash: str = '',
    metadata: Mapping[str, object] | None = None,
) -> ArtifactSourceMap:
    """Build one normalized artifact source map."""
    return ArtifactSourceMap(
        source_refs=source_refs or (),
        derived_refs=derived_refs or (),
        source_digest=source_digest,
        normalized_hash=normalized_hash,
        metadata=metadata or {},
    )


def build_artifact_envelope(  # noqa: PLR0913
    *,
    envelope_id: str = '',
    artifact_kind: str,
    owner_refs: object = None,
    subject_refs: object = None,
    artifact_refs: object = None,
    proof_refs: object = None,
    evidence_refs: object = None,
    chronicle_refs: object = None,
    token_budget_note: str = '',
    source_map: ArtifactSourceMap | Mapping[str, object] | None = None,
    metadata: Mapping[str, object] | None = None,
) -> ArtifactEnvelope:
    """Build one normalized artifact envelope."""
    return ArtifactEnvelope(
        envelope_id=envelope_id,
        artifact_kind=artifact_kind,
        owner_refs=owner_refs or (),
        subject_refs=subject_refs or (),
        artifact_refs=artifact_refs or (),
        proof_refs=proof_refs or (),
        evidence_refs=evidence_refs or (),
        chronicle_refs=chronicle_refs or (),
        token_budget_note=token_budget_note,
        source_map=_coerce_source_map(source_map or {}),
        metadata=metadata or {},
    )


def build_artifact_envelope_id(
    *,
    artifact_kind: str,
    source_map: ArtifactSourceMap,
) -> str:
    """Build a stable envelope id from kind and source-map identity."""
    suffix = (
        source_map.normalized_hash
        or source_map.source_digest
        or '__'.join(source_map.source_refs)
        or 'unresolved'
    )
    return f'envelope.{artifact_kind or "artifact"}.{suffix}'


def validate_artifact_envelope(envelope: ArtifactEnvelope) -> tuple[str, ...]:
    """Return validation issues for one terminal artifact envelope."""
    issues = []
    required_sequences = {
        'owner_refs': envelope.owner_refs,
        'subject_refs': envelope.subject_refs,
        'artifact_refs': envelope.artifact_refs,
        'proof_refs': envelope.proof_refs,
        'evidence_refs': envelope.evidence_refs,
        'chronicle_refs': envelope.chronicle_refs,
        'source_map.source_refs': envelope.source_map.source_refs,
        'source_map.derived_refs': envelope.source_map.derived_refs,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{envelope.envelope_id} missing {field_name}')
    if not envelope.artifact_kind:
        issues.append(f'{envelope.envelope_id} missing artifact_kind')
    if not envelope.token_budget_note:
        issues.append(f'{envelope.envelope_id} missing token_budget_note')
    return tuple(issues)


def artifact_envelope_summary_lines(envelope: ArtifactEnvelope) -> tuple[str, ...]:
    """Return compact human-readable envelope lines."""
    return (
        f'schema: {ARTIFACT_ENVELOPE_SCHEMA_VERSION}',
        f'envelope: {envelope.envelope_id} kind={envelope.artifact_kind}',
        f'refs: owners={len(envelope.owner_refs)} subjects={len(envelope.subject_refs)} '
        f'artifacts={len(envelope.artifact_refs)} sources={len(envelope.source_map.source_refs)} '
        f'derived={len(envelope.source_map.derived_refs)}',
        f'proof: proofs={len(envelope.proof_refs)} evidence={len(envelope.evidence_refs)} '
        f'chronicle={len(envelope.chronicle_refs)}',
        f'token_budget: {envelope.token_budget_note or "-"}',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_source_map(value: object) -> ArtifactSourceMap:
    if isinstance(value, ArtifactSourceMap):
        return value
    if not isinstance(value, Mapping):
        raise TypeError('source_map must be an ArtifactSourceMap or mapping')
    row = cast('Mapping[str, object]', value)
    return build_artifact_source_map(
        source_refs=row.get('source_refs'),
        derived_refs=row.get('derived_refs'),
        source_digest=str(row.get('source_digest') or ''),
        normalized_hash=str(row.get('normalized_hash') or ''),
        metadata=_metadata_mapping(row),
    )


def _metadata_mapping(value: Mapping[str, object]) -> Mapping[str, object]:
    metadata = value.get('metadata')
    if isinstance(metadata, Mapping):
        return cast('Mapping[str, object]', metadata)
    return {}
