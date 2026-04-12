"""Script registry helpers for data platform pipelines.

Responsibility: Define script registry helpers for data platform pipelines.
Usage: Use when evaluating or registering rules.
Boundary: No execution or IO; defines rules or registrations only.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_stdlib.resources.resolver import resolve_resource_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'HASH_PREFIX',
    'ScriptArtifact',
    'ScriptRegistry',
    'compute_hash_bytes',
    'compute_hash_path',
    'compute_hash_text',
    'is_valid_hash',
]

# ============================================================================
# Types and Constants
# ============================================================================

HASH_PREFIX = 'sha256:'

# ============================================================================
# Public API
# ============================================================================


def compute_hash_bytes(data: bytes) -> str:
    """Compute a sha256 hash string for raw bytes.

    Args:
        data (bytes): Raw byte payload to hash.

    Returns:
        str: ``.
    """
    digest = hashlib.sha256(data).hexdigest()
    return f'{HASH_PREFIX}{digest}'


def compute_hash_text(text: str) -> str:
    """Compute a sha256 hash string for text input.

    Args:
        text (str): Text payload to hash.

    Returns:
        str: ``.
    """
    return compute_hash_bytes(text.encode('utf-8'))


def compute_hash_path(path: str) -> str:
    """Compute a sha256 hash string for a file on disk or resource URI.

    Args:
        path (str): File path or resource URI to hash.

    Returns:
        str: ``.
    """
    path = normalize_non_empty_str(path, field='path')
    resolved = resolve_resource_path(path)
    payload = Path(resolved).read_bytes()
    return compute_hash_bytes(payload)


def is_valid_hash(value: object) -> bool:
    """Return True when value looks like a sha256 digest string.

    Args:
        value (object): Value to validate.

    Returns:
        bool: <digest>``.
    """
    if not isinstance(value, str):
        return False
    return value.startswith(HASH_PREFIX) and len(value) > len(HASH_PREFIX)


@frozen
class ScriptArtifact:
    """Immutable script artifact metadata entry.

    Attributes:
        script_id (str): Stored script id.
        path (str): Stored path.
        hash (str): Stored hash.
        owner (Optional[str]): Stored owner.
        params (Mapping[str, object]): Stored params.
        reads (Tuple[str, ...]): Stored reads.
        writes (Tuple[str, ...]): Stored writes.
        tags (Tuple[str, ...]): Stored tags.
    """

    script_id: str
    path: str
    hash: str
    owner: Optional[str] = None
    params: Mapping[str, object] = field(factory=dict)
    reads: Tuple[str, ...] = field(factory=tuple)
    writes: Tuple[str, ...] = field(factory=tuple)
    tags: Tuple[str, ...] = field(factory=tuple)

    def __attrs_post_init__(self) -> None:
        """Normalize script metadata after attrs initialization.

        Raises:
            ValueError: When hash is not a ``sha256:<digest>`` string.
            TypeError: When params is not a mapping.
        """
        object.__setattr__(
            self, 'script_id', normalize_non_empty_str(self.script_id, field='script_id')
        )
        object.__setattr__(self, 'path', normalize_non_empty_str(self.path, field='path'))
        hash_value = normalize_non_empty_str(self.hash, field='hash')
        if not is_valid_hash(hash_value):
            raise ValueError('hash must be a sha256:<digest> string')
        object.__setattr__(self, 'hash', hash_value)
        owner = _normalize_optional_str(self.owner, 'owner')
        object.__setattr__(self, 'owner', owner)
        if not isinstance(self.params, Mapping):
            raise TypeError('params must be a mapping')
        object.__setattr__(self, 'params', dict(self.params))
        object.__setattr__(self, 'reads', _normalize_str_sequence(self.reads, 'reads'))
        object.__setattr__(self, 'writes', _normalize_str_sequence(self.writes, 'writes'))
        object.__setattr__(self, 'tags', _normalize_str_sequence(self.tags, 'tags'))

    def to_dict(self) -> Dict[str, object]:
        """Return a serializable mapping for this script artifact.

        Returns:
            Dict[str, object]: Dictionary payload for registry serialization.
        """
        payload: Dict[str, object] = {
            'script.id': self.script_id,
            'script.path': self.path,
            'script.hash': self.hash,
        }
        if self.owner is not None:
            payload['script.owner'] = self.owner
        if self.params:
            payload['script.params'] = dict(self.params)
        if self.reads:
            payload['script.reads'] = list(self.reads)
        if self.writes:
            payload['script.writes'] = list(self.writes)
        if self.tags:
            payload['script.tags'] = list(self.tags)
        return payload

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> 'ScriptArtifact':
        """Create a ScriptArtifact from a registry payload mapping.

        Args:
            payload (Mapping[str, object]): Registry payload mapping.

        Returns:
            ScriptArtifact: ScriptArtifact instance.

        Raises:
            TypeError: When payload is not a mapping or has invalid shapes.
            ValueError: When required keys are missing.
        """
        if not isinstance(payload, Mapping):
            raise TypeError('script payload must be a mapping')
        if (
            'script.id' not in payload
            or 'script.path' not in payload
            or 'script.hash' not in payload
        ):
            raise ValueError('script payload missing required keys')
        return cls(
            script_id=str(payload.get('script.id')),
            path=str(payload.get('script.path')),
            hash=str(payload.get('script.hash')),
            owner=payload.get('script.owner') and str(payload.get('script.owner')),
            params=payload.get('script.params') or {},
            reads=_coerce_str_tuple(payload.get('script.reads')),
            writes=_coerce_str_tuple(payload.get('script.writes')),
            tags=_coerce_str_tuple(payload.get('script.tags')),
        )


class ScriptRegistry:
    """In-memory script registry with JSON helpers."""

    def __init__(self, entries: Optional[Sequence[ScriptArtifact]] = None) -> None:
        """Initialize a script registry.

        Args:
            entries (Optional[Sequence[ScriptArtifact]]): Optional initial script artifacts to register.
        """
        self._entries: Dict[str, ScriptArtifact] = {}
        for entry in entries or ():
            self.register(entry)

    def register(self, entry: ScriptArtifact) -> None:
        """Register a script artifact by its script_id.

        Args:
            entry (ScriptArtifact): Script artifact metadata.
        """
        self._entries[entry.script_id] = entry

    def get(self, script_id: str) -> Optional[ScriptArtifact]:
        """Return a script artifact by id if present.

        Args:
            script_id (str): Script identifier.

        Returns:
            Optional[ScriptArtifact]: Script artifact or None if missing.
        """
        return self._entries.get(script_id)

    def resolve(self, script_id: str) -> ScriptArtifact:
        """Resolve a script artifact by id or raise.

        Args:
            script_id (str): Script identifier.

        Returns:
            ScriptArtifact: Script artifact metadata.

        Raises:
            KeyError: When the script_id is not registered.
        """
        script_id = normalize_non_empty_str(script_id, field='script_id')
        entry = self._entries.get(script_id)
        if entry is None:
            raise KeyError(f'script {script_id!r} not found')
        return entry

    def entries(self) -> Tuple[ScriptArtifact, ...]:
        """Return all registered script artifacts sorted by id.

        Returns:
            Tuple[ScriptArtifact, ...]: Tuple of script artifacts.
        """
        return tuple(self._entries[key] for key in sorted(self._entries))

    def to_dict(self) -> Dict[str, object]:
        """Return registry content as a serializable dictionary.

        Returns:
            Dict[str, object]: Registry payload mapping.
        """
        return {
            'version': '1',
            'scripts': [entry.to_dict() for entry in self.entries()],
        }

    def to_json(self) -> str:
        """Return registry content as formatted JSON.

        Returns:
            str: JSON string payload.
        """
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def save_json(self, path: str) -> None:
        """Write registry JSON payload to disk.

        Args:
            path (str): Output file path.
        """
        path = normalize_non_empty_str(path, field='path')
        payload = self.to_json()
        write_text(Path(path), payload, encoding='utf-8')

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> 'ScriptRegistry':
        """Create a ScriptRegistry from a payload mapping.

        Args:
            payload (Mapping[str, object]): Registry payload mapping.

        Returns:
            ScriptRegistry: ScriptRegistry instance.

        Raises:
            TypeError: When payload or script entries are invalid.
        """
        if not isinstance(payload, Mapping):
            raise TypeError('registry payload must be a mapping')
        if 'scripts' not in payload:
            raise TypeError('registry payload must include scripts')
        items = payload.get('scripts')
        if not isinstance(items, Iterable):
            raise TypeError('registry scripts must be a list')
        entries = [ScriptArtifact.from_dict(item) for item in items]
        return cls(entries=entries)

    @classmethod
    def from_json(cls, text: str) -> 'ScriptRegistry':
        """Create a ScriptRegistry from a JSON payload string.

        Args:
            text (str): JSON payload string.

        Returns:
            ScriptRegistry: ScriptRegistry instance.
        """
        payload = json.loads(text)
        return cls.from_dict(payload)

    @classmethod
    def load_json(cls, path: str) -> 'ScriptRegistry':
        """Load a ScriptRegistry from a JSON file.

        Args:
            path (str): File path to read.

        Returns:
            ScriptRegistry: ScriptRegistry instance.
        """
        path = normalize_non_empty_str(path, field='path')
        payload = read_text(Path(path), encoding='utf-8')
        return cls.from_json(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_str_sequence(values: Iterable[str], field_name: str) -> Tuple[str, ...]:
    """Normalize str sequence.

    Args:
        values (Iterable[str]): Input values.
        field_name (str): Input field name.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    normalized = []
    for value in values:
        normalized.append(normalize_non_empty_str(value, field=field_name))
    return tuple(normalized)


def _normalize_optional_str(value: Optional[str], field_name: str) -> Optional[str]:
    """Normalize optional str.

    Args:
        value (Optional[str]): Input value.
        field_name (str): Input field name.

    Returns:
        Optional[str]: Computed result.
    """
    if value is None:
        return None
    return normalize_non_empty_str(value, field=field_name)


def _coerce_str_tuple(value: object) -> Tuple[str, ...]:
    """Coerce str tuple.

    Args:
        value (object): Input value.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, Iterable):
        return ()
    return tuple(str(item) for item in value)
