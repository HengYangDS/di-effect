"""Doctor CLI data models.

Responsibility: Define data structures for doctor config and plugin status.
Usage: Use to serialize doctor command outputs.
Boundary: Does not perform validation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.doctor.serializers import _safe_json

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ConfigValue',
    'PluginInfo',
]

# ============================================================================
# Public API
# ============================================================================


class PluginInfo(object):
    __slots__ = (
        'app',
        'distribution',
        'entrypoint',
        'manifest',
        'manifest_errors',
        'message',
        'name',
        'status',
        'version',
    )

    def __init__(  # noqa: PLR0913
        self,
        name: str,
        status: str,
        *,
        message: Optional[str] = None,
        app: Optional[object] = None,
        entrypoint: Optional[str] = None,
        distribution: Optional[str] = None,
        version: Optional[str] = None,
        manifest: Optional[dict] = None,
        manifest_errors: Optional[List[dict]] = None,
    ) -> None:
        self.name = name
        self.status = status
        self.message = message
        self.app = app
        self.entrypoint = entrypoint
        self.distribution = distribution
        self.version = version
        self.manifest = manifest
        self.manifest_errors = manifest_errors

    def to_dict(self, *, verbose: bool = False) -> dict:
        payload: Dict[str, object] = {
            'name': self.name,
            'status': self.status,
            'message': self.message,
        }
        if verbose:
            payload['entrypoint'] = self.entrypoint
            payload['distribution'] = self.distribution
            payload['version'] = self.version
            if self.manifest is not None:
                payload['manifest'] = _safe_json(self.manifest)
            if self.manifest_errors:
                payload['manifest_errors'] = _safe_json(self.manifest_errors)
        return payload


class ConfigValue(object):
    __slots__ = ('key', 'source', 'value')

    def __init__(self, key: str, value: object, source: str) -> None:
        self.key = key
        self.value = value
        self.source = source

    def to_dict(self) -> dict:
        return {
            'value': _safe_json(self.value),
            'source': self.source,
        }
