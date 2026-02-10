"""Contract test helpers for observability plugins."""

from typing import Iterable
from typing import Optional

from di_effect_core.events import EVENT_SCHEMA_VERSION
from di_effect_observability.manifest import PluginManifest


def assert_manifest(
    plugin: object,
    *,
    require_capabilities: Optional[Iterable[str]] = None,
    require_events: Optional[Iterable[str]] = None,
) -> PluginManifest:
    manifest = getattr(plugin, 'manifest', None)
    if not callable(manifest):
        raise AssertionError('plugin must expose manifest()')
    value = manifest()
    if not isinstance(value, PluginManifest):
        raise AssertionError('plugin manifest must be PluginManifest')
    if value.schema_version != EVENT_SCHEMA_VERSION:
        raise AssertionError('plugin manifest schema_version mismatch')
    if require_capabilities:
        missing = [cap for cap in require_capabilities if cap not in value.capabilities]
        if missing:
            raise AssertionError('missing capabilities: {}'.format(', '.join(missing)))
    if require_events:
        missing = [event for event in require_events if event not in value.events]
        if missing:
            raise AssertionError('missing events: {}'.format(', '.join(missing)))
    return value


__all__ = [
    'assert_manifest',
]
