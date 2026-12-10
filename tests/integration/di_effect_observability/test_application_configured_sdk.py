"""The plugin under an SDK the application configured: nested spans, and attributes with values."""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
import sys
from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

TIMEOUT = 120
# The application: it never imports OpenTelemetry itself, builds the plugin first, then configures
# the SDK's provider with an in-memory exporter and resolves a dependency that needs another one.
APPLICATION = '''
"""Resolve a nested dependency and report the spans an application-configured exporter received."""

import json
import sys

from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

report = {"imported_before": "opentelemetry.trace" in sys.modules}
plugin = OpenTelemetryPlugin()
report["enabled"] = plugin.enabled

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exporter = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(exporter))
trace.set_tracer_provider(provider)

from di_effect_core.events.context import event_context
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope


class Database:
    pass


class Service:
    def __init__(self, database: Inject[Database]) -> None:
        self.database = database


hooks = HookManager()
hooks.register(plugin)
injector = Injector(hooks=hooks)
injector.register(Database, scope=Scope.TRANSIENT)
injector.register(Service, scope=Scope.TRANSIENT)
with event_context(run_id="run-1"), injector.scope():
    injector.resolve(Service)

report["spans"] = [
    {
        "name": span.name,
        "parent": format(span.parent.span_id, "016x") if span.parent else None,
        "self": format(span.context.span_id, "016x"),
        "trace": format(span.context.trace_id, "032x"),
        "attributes": dict(span.attributes),
    }
    for span in exporter.get_finished_spans()
]
print(json.dumps(report))
'''

# ============================================================================
# Tests
# ============================================================================


def test_an_application_configured_exporter_receives_nested_resolution_spans(
    tmp_path: Path,
) -> None:
    script = tmp_path / "application.py"
    script.write_text(APPLICATION, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-I", str(script)],
        check=False,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        cwd=tmp_path,
    )

    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["imported_before"] is False
    assert report["enabled"] is True
    resolutions = {
        span["name"]: span for span in report["spans"] if span["name"].startswith("di.resolve.")
    }
    assert sorted(resolutions) == ["di.resolve.Database", "di.resolve.Service"]
    outer = resolutions["di.resolve.Service"]
    inner = resolutions["di.resolve.Database"]
    assert inner["parent"] == outer["self"]
    assert inner["trace"] == outer["trace"]
    empty = [
        (span["name"], key)
        for span in report["spans"]
        for key, value in span["attributes"].items()
        if value is None or value == ""
    ]
    assert empty == []
