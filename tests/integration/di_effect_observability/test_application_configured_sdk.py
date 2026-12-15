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
# The application: it builds the plugin before `opentelemetry.trace` is in sys.modules, then
# configures the SDK's provider with an in-memory exporter and resolves a dependency that needs
# another one. It also emits a span with an empty context, so that the attribute-omission
# behaviour of `_present` is exercised in a span whose context genuinely carries no values.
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
from di_effect_core.events.envelope import build_event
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

# A span whose context carries no values at all: the injector fills registry and graph versions, so
# a resolution cannot produce a missing attribute. Events emitted with an empty context can, and
# the plugin must leave those attributes out rather than record a valueless one. A separate plugin
# instance with its own exporter keeps this span out of the nesting report.
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin as _Plugin

bare_exporter = InMemorySpanExporter()
bare_provider = TracerProvider()
bare_provider.add_span_processor(SimpleSpanProcessor(bare_exporter))
bare_plugin = _Plugin()
bare_plugin.tracer = bare_provider.get_tracer("probe")
empty_context: dict[str, object] = {}
bare_plugin.on_event(
    build_event(
        "di.resolve.start",
        payload={"dependency": "demo", "scope": "request"},
        context=empty_context,
    )
)
bare_plugin.on_event(
    build_event(
        "di.resolve.end",
        payload={"dependency": "demo", "duration_ms": 1.0},
        context=empty_context,
    )
)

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
report["bare_spans"] = [
    {"name": span.name, "attributes": dict(span.attributes)}
    for span in bare_exporter.get_finished_spans()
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
        [sys.executable, "-I", "-B", str(script)],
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
    # The span emitted with an empty context must carry no None or empty-string attribute: _present
    # must have filtered them out.
    (bare,) = report["bare_spans"]
    empty = [key for key, value in bare["attributes"].items() if value is None or value == ""]
    assert empty == []
