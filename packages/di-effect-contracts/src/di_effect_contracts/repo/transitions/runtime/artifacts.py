"""Transition runtime artifact contracts.

Responsibility: define normalized content or projection artifacts referenced by transition plans,
runs, evidence bundles, and Chronicle projections.
Usage: import from transition planners and capability/governance compilers that need
provider-neutral artifact refs.
Boundary: artifact value construction only; no backend execution or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from typing import cast

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen
from di_effect_foundation.runtime.map_backend import MapBackend
from di_effect_foundation.runtime.map_backend import map_backend

from .normalization import normalize_transition_runtime_text
from .normalization import normalize_transition_runtime_tokens

# ============================================================================
# Public API
# ============================================================================


@frozen
class TransitionArtifact:
    """Normalized content or projection artifact referenced by a transition."""

    artifact_id: str
    kind: str
    subject_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    source_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    source_digest: str = ''
    normalized_hash: str = ''
    compiler_id: str = ''
    compiler_version: str = ''
    projection_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize artifact text fields and derive a stable id when omitted."""
        kind = normalize_transition_runtime_text(self.kind).lower() or 'artifact'
        source_digest = normalize_transition_runtime_text(self.source_digest)
        normalized_hash = normalize_transition_runtime_text(self.normalized_hash)
        compiler_id = normalize_transition_runtime_text(self.compiler_id)
        compiler_version = normalize_transition_runtime_text(self.compiler_version)
        artifact_id = normalize_transition_runtime_text(self.artifact_id)
        if not artifact_id:
            artifact_id = build_transition_artifact_id(
                kind=kind,
                normalized_hash=normalized_hash,
                source_digest=source_digest,
                source_refs=self.source_refs,
            )
        object.__setattr__(self, 'artifact_id', artifact_id)
        object.__setattr__(self, 'kind', kind)
        object.__setattr__(self, 'source_digest', source_digest)
        object.__setattr__(self, 'normalized_hash', normalized_hash)
        object.__setattr__(self, 'compiler_id', compiler_id)
        object.__setattr__(self, 'compiler_version', compiler_version)


def build_transition_artifact(  # noqa: PLR0913
    *,
    artifact_id: str = '',
    kind: str,
    subject_refs: object = None,
    source_refs: object = None,
    source_digest: str = '',
    normalized_hash: str = '',
    compiler_id: str = '',
    compiler_version: str = '',
    projection_refs: object = None,
    evidence_refs: object = None,
    metadata: Mapping[str, object] | None = None,
) -> TransitionArtifact:
    """Build one normalized transition artifact."""
    return TransitionArtifact(
        artifact_id=artifact_id,
        kind=kind,
        subject_refs=subject_refs or (),
        source_refs=source_refs or (),
        source_digest=source_digest,
        normalized_hash=normalized_hash,
        compiler_id=compiler_id,
        compiler_version=compiler_version,
        projection_refs=projection_refs or (),
        evidence_refs=evidence_refs or (),
        metadata=metadata or {},
    )


def coerce_transition_artifact(value: object) -> TransitionArtifact:
    """Return one transition artifact from an artifact object or mapping row."""
    if isinstance(value, TransitionArtifact):
        return value
    if not isinstance(value, Mapping):
        raise TypeError('transition artifact must be a TransitionArtifact or mapping')
    row = cast(Mapping[str, object], value)
    return build_transition_artifact(
        artifact_id=str(row.get('artifact_id') or row.get('id') or ''),
        kind=str(row.get('kind') or ''),
        subject_refs=row.get('subject_refs'),
        source_refs=row.get('source_refs'),
        source_digest=str(row.get('source_digest') or ''),
        normalized_hash=str(row.get('normalized_hash') or ''),
        compiler_id=str(row.get('compiler_id') or ''),
        compiler_version=str(row.get('compiler_version') or ''),
        projection_refs=row.get('projection_refs'),
        evidence_refs=row.get('evidence_refs'),
        metadata=_metadata_mapping(row),
    )


def coerce_transition_artifacts(value: object) -> tuple[TransitionArtifact, ...]:
    """Return normalized transition artifacts from an iterable source."""
    if value in (None, ''):
        return ()
    if isinstance(value, TransitionArtifact):
        return (value,)
    if not isinstance(value, (list, tuple)):
        raise TypeError('transition artifacts must be a sequence')
    return tuple(coerce_transition_artifact(item) for item in value)


def build_transition_artifact_id(
    *,
    kind: str,
    normalized_hash: str = '',
    source_digest: str = '',
    source_refs: Iterable[str] = (),
) -> str:
    """Build a stable transition artifact id."""
    source_ref_suffix = '__'.join(normalize_transition_runtime_tokens(tuple(source_refs)))
    suffix = normalized_hash or source_digest or source_ref_suffix or 'unresolved'
    return 'artifact.{}.{}'.format(kind or 'artifact', suffix)


# ============================================================================
# Private Helpers
# ============================================================================


def _metadata_mapping(value: Mapping[str, object]) -> Mapping[str, object]:
    metadata = value.get('metadata')
    if isinstance(metadata, Mapping):
        return cast(Mapping[str, object], metadata)
    return {}
