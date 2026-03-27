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

from di_effect_cli.doctor.serializers import safe_json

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
    """Serializable view of a plugin's health and metadata."""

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

    def __init__(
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
        """Initialize plugin status details.

        Args:
            name (str): Plugin name.
            status (str): Plugin status label.
            message (Optional[str]): Optional status message.
            app (Optional[object]): Optional application instance.
            entrypoint (Optional[str]): Optional entry point string.
            distribution (Optional[str]): Optional distribution name.
            version (Optional[str]): Optional distribution version.
            manifest (Optional[dict]): Optional plugin manifest content.
            manifest_errors (Optional[List[dict]]): Optional manifest validation errors.
        """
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
        """Serialize the plugin status for output.

        Args:
            verbose (bool): Whether to include manifest and distribution details.

        Returns:
            dict: Dictionary payload for CLI output.
        """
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
                payload['manifest'] = safe_json(self.manifest)
            if self.manifest_errors:
                payload['manifest_errors'] = safe_json(self.manifest_errors)
        return payload


class ConfigValue(object):
    """Serializable view of a resolved configuration value."""

    __slots__ = ('key', 'source', 'value')

    def __init__(self, key: str, value: object, source: str) -> None:
        """Initialize a config value snapshot.

        Args:
            key (str): Config key name.
            value (object): Resolved config value.
            source (str): Source label for the value.
        """
        self.key = key
        self.value = value
        self.source = source

    def to_dict(self) -> dict:
        """Serialize the config value for output.

        Returns:
            dict: Dictionary payload for CLI output.
        """
        return {
            'value': safe_json(self.value),
            'source': self.source,
        }
