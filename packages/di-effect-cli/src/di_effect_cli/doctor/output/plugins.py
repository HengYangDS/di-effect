"""Doctor plugin output contracts.

Responsibility: Define serializable plugin health payloads for doctor commands.
Usage: Use when rendering plugin inspection results.
Boundary: Does not perform validation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.doctor.output.serializers import safe_json
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class PluginInfo:
    """Serializable view of a plugin's health and metadata."""

    name: str
    status: str
    message: Optional[str] = None
    app: Optional[object] = None
    entrypoint: Optional[str] = None
    distribution: Optional[str] = None
    version: Optional[str] = None
    manifest: Optional[dict] = None
    manifest_errors: Optional[List[dict]] = None

    def to_dict(self, *, verbose: bool = False) -> dict:
        """Serialize the plugin status for output."""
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
