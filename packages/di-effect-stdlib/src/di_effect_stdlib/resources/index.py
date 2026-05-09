"""Resource index helpers.

Responsibility: Load and index resource record sets for URI and CID lookups.
Usage: Used by resource resolvers and CLI tooling for indexed lookups.
Boundary: Minimal IO for index loading.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.resources.model.record import ResourceRecord

# ============================================================================
# Public API
# ============================================================================


class ResourceRegistry:
    """In-memory registry of resource records.

    Notes:
        Stores lookups by URI and content ID for fast resolution.
    """

    def __init__(self, entries: Optional[Iterable[ResourceRecord]] = None) -> None:
        """Initialize the registry."""
        self._entries: Dict[str, ResourceRecord] = {}
        self._by_cid: Dict[str, ResourceRecord] = {}
        for entry in entries or ():
            self.register(entry)

    def register(self, entry: ResourceRecord) -> None:
        """Register a resource record."""
        self._entries[entry.uri] = entry
        self._by_cid[entry.cid] = entry

    def get(self, uri: str) -> Optional[ResourceRecord]:
        """Lookup a resource record by URI."""
        return self._entries.get(uri)

    def find_by_cid(self, cid: str) -> Optional[ResourceRecord]:
        """Lookup a resource record by content ID."""
        return self._by_cid.get(cid)

    def entries(self) -> Tuple[ResourceRecord, ...]:
        """Return registered records sorted by URI."""
        return tuple(self._entries[key] for key in sorted(self._entries))

    @classmethod
    def from_dict(cls, payload: dict) -> 'ResourceRegistry':
        """Build a registry from a dictionary payload."""
        if not isinstance(payload, dict):
            raise TypeError('registry payload must be a mapping')
        if 'resources' not in payload:
            raise TypeError('registry payload must include resources')
        items = payload.get('resources')
        if not isinstance(items, Iterable):
            raise TypeError('registry resources must be a list')
        entries = [ResourceRecord.from_dict(dict(item)) for item in items]
        return cls(entries=entries)

    @classmethod
    def from_json(cls, text: str) -> 'ResourceRegistry':
        """Build a registry from JSON text."""
        payload = json.loads(text)
        return cls.from_dict(payload)

    @classmethod
    def load_json(cls, path: str) -> 'ResourceRegistry':
        """Load a registry from a JSON file."""
        path = normalize_non_empty_str(path, field='path')
        payload = read_text(Path(path), encoding='utf-8')
        return cls.from_json(payload)
