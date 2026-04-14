"""Contract tests for observability plugin manifests."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
from di_effect_adapters.observability.contracts import assert_manifest
from di_effect_adapters.observability.logging import StructuredLoggingPlugin
from di_effect_adapters.observability.manifest import PluginManifest
from di_effect_adapters.observability.metrics import MetricsPlugin
from di_effect_adapters.observability.plugins.opentelemetry import OpenTelemetryPlugin

# ============================================================================
# Tests
# ============================================================================


def test_logging_plugin_manifest():
    assert_manifest(StructuredLoggingPlugin(), require_capabilities=('logging',))


def test_metrics_plugin_manifest():
    assert_manifest(MetricsPlugin(enabled=False), require_capabilities=('metrics',))


def test_opentelemetry_plugin_manifest():
    assert_manifest(OpenTelemetryPlugin(enabled=False), require_capabilities=('opentelemetry',))


def test_manifest_accepts_required_events():
    assert_manifest(StructuredLoggingPlugin(), require_events=('di.*',))


def test_manifest_requires_manifest_method():
    class _Plugin:
        pass

    with pytest.raises(AttributeError, match='manifest'):
        assert_manifest(_Plugin())


def test_manifest_requires_plugin_manifest_type():
    class _Plugin:
        def manifest(self):
            return {'name': 'demo'}

    with pytest.raises(TypeError, match='PluginManifest'):
        assert_manifest(_Plugin())


def test_manifest_schema_version_mismatch():
    class _Plugin:
        def manifest(self):
            return PluginManifest(
                name='demo',
                plugin_type='observability',
                schema_version=EVENT_SCHEMA_VERSION + 1,
            )

    with pytest.raises(AssertionError, match='schema_version'):
        assert_manifest(_Plugin())


def test_manifest_missing_capabilities_or_events():
    class _Plugin:
        def manifest(self):
            return PluginManifest(name='demo', plugin_type='observability')

    with pytest.raises(AssertionError, match='capabilities'):
        assert_manifest(_Plugin(), require_capabilities=('missing',))

    with pytest.raises(AssertionError, match='events'):
        assert_manifest(_Plugin(), require_events=('missing.event',))


def test_manifest_rejects_non_positive_schema_version():
    with pytest.raises(ValueError, match='schema_version'):
        PluginManifest(name='demo', plugin_type='observability', schema_version=0)
