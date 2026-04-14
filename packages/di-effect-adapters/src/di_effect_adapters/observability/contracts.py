"""Contract test helpers for observability plugins.

Responsibility: Define contract test helpers for observability plugins.
Usage: Use in tests to validate observability plugin manifests.
Boundary: No runtime behavior beyond definitions.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_core.optional import require_callable
from di_effect_adapters.observability.manifest import PluginManifest

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'assert_manifest',
]

# ============================================================================
# Public API
# ============================================================================


def assert_manifest(
    plugin: object,
    *,
    require_capabilities: Optional[Iterable[str]] = None,
    require_events: Optional[Iterable[str]] = None,
) -> PluginManifest:
    """Assert that a plugin exposes a valid manifest.

    Args:
        plugin (object): Plugin instance to validate.
        require_capabilities (Optional[Iterable[str]]): Capabilities that must be present.
        require_events (Optional[Iterable[str]]): Event names that must be present.

    Returns:
        PluginManifest: Validated plugin manifest.

    Raises:
        AssertionError: If the manifest schema or requirements do not match.
        AttributeError: If the plugin does not expose a manifest method.
        TypeError: If the plugin manifest is not PluginManifest.
    """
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
