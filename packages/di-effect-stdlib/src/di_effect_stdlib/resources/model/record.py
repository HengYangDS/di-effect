"""Resource registry record model.

Responsibility: Define normalized registry records for indexed resources.
Usage: Imported by resource registries and resolver helpers.
Boundary: No filesystem IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional
from typing import Tuple
from typing import Type

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ResourceRecord:
    """Resource registry record."""

    uri: str
    cid: str
    type: str
    pack: str
    path: Optional[str] = None
    version: Optional[str] = None
    dialect: Optional[str] = None
    owner: Optional[str] = None
    tags: Tuple[str, ...] = ()

    def __attrs_post_init__(self) -> None:
        """Normalize record fields and tags."""
        object.__setattr__(self, 'uri', normalize_non_empty_str(self.uri, field='uri'))
        object.__setattr__(self, 'cid', normalize_non_empty_str(self.cid, field='cid'))
        if self.path:
            object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        else:
            object.__setattr__(self, 'path', None)
        object.__setattr__(self, 'type', normalize_non_empty_str(self.type, field='type'))
        object.__setattr__(self, 'pack', normalize_non_empty_str(self.pack, field='pack'))
        if self.version is not None:
            object.__setattr__(
                self,
                'version',
                normalize_non_empty_str(self.version, field='version'),
            )
        if self.dialect is not None:
            object.__setattr__(
                self,
                'dialect',
                normalize_non_empty_str(self.dialect, field='dialect'),
            )
        if self.owner is not None:
            object.__setattr__(
                self,
                'owner',
                normalize_non_empty_str(self.owner, field='owner'),
            )
        object.__setattr__(self, 'tags', _normalize_tags(self.tags))

    @classmethod
    def from_dict(cls: Type['ResourceRecord'], payload: dict) -> 'ResourceRecord':
        """Build a resource record from a mapping."""
        return cls(
            uri=str(payload.get('uri') or ''),
            cid=str(payload.get('cid') or ''),
            path=payload.get('path') and str(payload.get('path')),
            type=str(payload.get('type') or ''),
            pack=str(payload.get('pack') or ''),
            version=payload.get('version') and str(payload.get('version')),
            dialect=payload.get('dialect') and str(payload.get('dialect')),
            owner=payload.get('owner') and str(payload.get('owner')),
            tags=_coerce_tags(payload.get('tags')),
        )


# ============================================================================
# Private Helpers
# ============================================================================


def _coerce_tags(value: object) -> Tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if isinstance(value, Iterable):
        return tuple(str(item) for item in value)
    return ()


def _normalize_tags(tags: Iterable[str]) -> Tuple[str, ...]:
    normalized = []
    for tag in tags:
        normalized.append(normalize_non_empty_str(tag, field='tag'))
    return tuple(normalized)
