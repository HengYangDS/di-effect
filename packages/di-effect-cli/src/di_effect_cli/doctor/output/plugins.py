"""Doctor plugin output contracts.

Responsibility: Define serializable plugin health payloads for doctor commands.
Usage: Use when rendering plugin inspection results.
Boundary: Does not perform validation or IO.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

from typing import TYPE_CHECKING

from attrs import frozen

from di_effect_cli.doctor.output.serializers import safe_json

if TYPE_CHECKING:
    from cyclopts import App

# ============================================================================
# Public API
# ============================================================================


@frozen
class PluginInfo:
    """Serializable view of a plugin's health and metadata."""

    name: str
    status: str
    message: str | None = None
    app: App | None = None
    entrypoint: str | None = None
    distribution: str | None = None
    version: str | None = None
    manifest: dict | None = None
    manifest_errors: list[dict] | None = None

    def to_dict(self, *, verbose: bool = False) -> dict:
        """Serialize the plugin status for output."""
        payload: dict[str, object] = {
            "name": self.name,
            "status": self.status,
            "message": self.message,
        }
        if verbose:
            payload["entrypoint"] = self.entrypoint
            payload["distribution"] = self.distribution
            payload["version"] = self.version
            if self.manifest is not None:
                payload["manifest"] = safe_json(self.manifest)
            if self.manifest_errors:
                payload["manifest_errors"] = safe_json(self.manifest_errors)
        return payload
