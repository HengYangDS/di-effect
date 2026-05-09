"""Code artifact registry surface.

Responsibility: provide code artifact registry state and JSON helpers.
Usage: import CodeArtifactRegistry from this module.
Boundary: registry state and JSON IO only; hashing and artifact shape live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_data.artifacts.code.model import CodeArtifact
from di_effect_stdlib.config.loaders.formats.json.dump import dump_json_document
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Public API
# ============================================================================


class CodeArtifactRegistry:
    """In-memory code artifact registry with JSON helpers."""

    def __init__(self, entries: Optional[Sequence[CodeArtifact]] = None) -> None:
        """Initialize a code artifact registry."""
        self._entries: Dict[str, CodeArtifact] = {}
        for entry in entries or ():
            self.register(entry)

    def register(self, entry: CodeArtifact) -> None:
        """Register a code artifact by its artifact_id."""
        self._entries[entry.artifact_id] = entry

    def get(self, artifact_id: str) -> Optional[CodeArtifact]:
        """Return a code artifact by id if present."""
        return self._entries.get(artifact_id)

    def resolve(self, artifact_id: str) -> CodeArtifact:
        """Resolve a code artifact by id or raise."""
        artifact_id = normalize_non_empty_str(artifact_id, field='artifact_id')
        entry = self._entries.get(artifact_id)
        if entry is None:
            raise KeyError(f'code artifact {artifact_id!r} not found')
        return entry

    def entries(self) -> Tuple[CodeArtifact, ...]:
        """Return all registered code artifacts sorted by id."""
        return tuple(self._entries[key] for key in sorted(self._entries))

    def to_dict(self) -> Dict[str, object]:
        """Return registry content as a serializable dictionary."""
        return {
            'version': '1',
            'artifacts': [entry.to_dict() for entry in self.entries()],
        }

    def to_json(self) -> str:
        """Return registry content as formatted JSON."""
        return dump_json_document(self.to_dict(), indent=2, sort_keys=True)

    def save_json(self, path: str) -> None:
        """Write registry JSON payload to disk."""
        path = normalize_non_empty_str(path, field='path')
        payload = self.to_json()
        write_text(Path(path), payload, encoding='utf-8')

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> 'CodeArtifactRegistry':
        """Create a CodeArtifactRegistry from a payload mapping."""
        if not isinstance(payload, Mapping):
            raise TypeError('registry payload must be a mapping')
        if 'artifacts' not in payload:
            raise TypeError('registry payload must include artifacts')
        items = payload.get('artifacts')
        if not isinstance(items, Iterable):
            raise TypeError('registry artifacts must be a list')
        entries = []
        for item in items:
            if not isinstance(item, Mapping):
                raise TypeError('registry artifact entries must be mappings')
            entries.append(CodeArtifact.from_dict(cast(Mapping[str, object], item)))
        return cls(entries=entries)

    @classmethod
    def from_json(cls, text: str) -> 'CodeArtifactRegistry':
        """Create a CodeArtifactRegistry from a JSON payload string."""
        payload = json.loads(text)
        return cls.from_dict(payload)

    @classmethod
    def load_json(cls, path: str) -> 'CodeArtifactRegistry':
        """Load a CodeArtifactRegistry from a JSON file."""
        path = normalize_non_empty_str(path, field='path')
        payload = read_text(Path(path), encoding='utf-8')
        return cls.from_json(payload)
