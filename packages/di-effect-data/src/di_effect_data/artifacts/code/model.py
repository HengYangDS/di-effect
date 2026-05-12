"""Code artifact metadata model.

Responsibility: define the immutable code artifact payload and serialization contract.
Usage: imported by the registry surface and tests that need artifact records.
Boundary: no filesystem, JSON, or registry state.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.artifacts.code.hashing import is_valid_hash

# ============================================================================
# Public API
# ============================================================================


@frozen
class CodeArtifact:
    """Immutable code artifact metadata entry."""

    artifact_id: str
    path: str
    hash: str
    owner: Optional[str] = None
    params: Mapping[str, object] = field(factory=dict)
    reads: Tuple[str, ...] = field(factory=tuple)
    writes: Tuple[str, ...] = field(factory=tuple)
    tags: Tuple[str, ...] = field(factory=tuple)

    def __attrs_post_init__(self) -> None:
        """Normalize code artifact metadata after attrs initialization."""
        object.__setattr__(
            self,
            'artifact_id',
            normalize_non_empty_str(self.artifact_id, field='artifact_id'),
        )
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        hash_value = normalize_non_empty_str(self.hash, field='hash')
        if not is_valid_hash(hash_value):
            raise ValueError('hash must be a sha256:<digest> string')
        object.__setattr__(self, 'hash', hash_value)
        owner = _normalize_optional_str(self.owner, 'owner')
        object.__setattr__(self, 'owner', owner)
        if not isinstance(self.params, MappingABC):
            raise TypeError('params must be a mapping')
        object.__setattr__(self, 'params', dict(self.params))
        object.__setattr__(self, 'reads', _normalize_str_sequence(self.reads, 'reads'))
        object.__setattr__(self, 'writes', _normalize_str_sequence(self.writes, 'writes'))
        object.__setattr__(self, 'tags', _normalize_str_sequence(self.tags, 'tags'))

    def to_dict(self) -> Dict[str, object]:
        """Return a serializable mapping for this code artifact."""
        payload: Dict[str, object] = {
            'code.id': self.artifact_id,
            'code.path': self.path,
            'code.hash': self.hash,
        }
        if self.owner is not None:
            payload['code.owner'] = self.owner
        if self.params:
            payload['code.params'] = dict(self.params)
        if self.reads:
            payload['code.reads'] = list(self.reads)
        if self.writes:
            payload['code.writes'] = list(self.writes)
        if self.tags:
            payload['code.tags'] = list(self.tags)
        return payload

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> 'CodeArtifact':
        """Create a CodeArtifact from a registry payload mapping."""
        if not isinstance(payload, Mapping):
            raise TypeError('code artifact payload must be a mapping')
        if 'code.id' not in payload or 'code.path' not in payload or 'code.hash' not in payload:
            raise ValueError('code artifact payload missing required keys')
        owner_value = payload.get('code.owner')
        params_value = payload.get('code.params')
        params_mapping = (
            cast(Mapping[object, object], params_value) if isinstance(params_value, Mapping) else {}
        )
        return cls(
            artifact_id=str(payload.get('code.id')),
            path=str(payload.get('code.path')),
            hash=str(payload.get('code.hash')),
            owner=str(owner_value) if owner_value is not None else None,
            params={str(key): value for key, value in params_mapping.items()},
            reads=_coerce_str_tuple(payload.get('code.reads')),
            writes=_coerce_str_tuple(payload.get('code.writes')),
            tags=_coerce_str_tuple(payload.get('code.tags')),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_str_sequence(values: Iterable[str], field_name: str) -> Tuple[str, ...]:
    """Normalize a string sequence."""
    normalized = []
    for value in values:
        normalized.append(normalize_non_empty_str(value, field=field_name))
    return tuple(normalized)


def _normalize_optional_str(value: Optional[str], field_name: str) -> Optional[str]:
    """Normalize an optional string."""
    if value is None:
        return None
    return normalize_non_empty_str(value, field=field_name)


def _coerce_str_tuple(value: object) -> Tuple[str, ...]:
    """Coerce a value into a string tuple."""
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, Iterable):
        return ()
    return tuple(str(item) for item in value)
