"""Contract tests for observability plugin manifests."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_observability.contracts import assert_manifest
from di_effect_observability.logging import StructuredLoggingPlugin
from di_effect_observability.metrics import MetricsPlugin
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

# ============================================================================
# Tests
# ============================================================================


def test_logging_plugin_manifest():
    assert_manifest(StructuredLoggingPlugin(), require_capabilities=('logging',))


def test_metrics_plugin_manifest():
    assert_manifest(MetricsPlugin(enabled=False), require_capabilities=('metrics',))


def test_opentelemetry_plugin_manifest():
    assert_manifest(OpenTelemetryPlugin(enabled=False), require_capabilities=('opentelemetry',))
