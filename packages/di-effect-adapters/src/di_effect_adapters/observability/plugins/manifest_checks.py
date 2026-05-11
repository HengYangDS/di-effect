"""Manifest assertions for observability plugins.

Responsibility: Validate plugin manifests exposed by observability plugins.
Usage: Use in tests to assert schema, capability, and event coverage.
Boundary: Assertion helpers only; plugin runtime behavior lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.optional.core import require_callable
from di_effect_observability.plugins.manifest import PluginManifest

# ============================================================================
# Public API
# ============================================================================


def assert_manifest(
    plugin: object,
    *,
    require_capabilities: Optional[Iterable[str]] = None,
    require_events: Optional[Iterable[str]] = None,
) -> PluginManifest:
    """Assert that a plugin exposes a valid manifest."""
    message = 'plugin must expose manifest()'
    try:
        manifest = require_callable(
            getattr(plugin, 'manifest', None),
            message=message,
        )
    except AttributeError as exc:
        raise AttributeError(message) from exc
    value = manifest()
    if not isinstance(value, PluginManifest):
        raise TypeError('plugin manifest must be PluginManifest')
    if value.schema_version != EVENT_SCHEMA_VERSION:
        raise AssertionError('plugin manifest schema_version mismatch')
    if require_capabilities:
        missing = [cap for cap in require_capabilities if cap not in value.capabilities]
        if missing:
            raise AssertionError(f'missing capabilities: {", ".join(missing)}')
    if require_events:
        missing = [event for event in require_events if event not in value.events]
        if missing:
            raise AssertionError(f'missing events: {", ".join(missing)}')
    return value
