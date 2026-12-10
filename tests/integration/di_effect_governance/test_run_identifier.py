"""A run's lineage event and the spans of the same run carry one identifier."""

# ============================================================================
# Imports
# ============================================================================

from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from di_effect_core.events.context import current_event_context
from di_effect_core.events.context import event_context
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.core import Injector
from di_effect_core.registry.scope import Scope
from di_effect_governance.lineage.openlineage import openlineage_run_event
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

# ============================================================================
# Test Data
# ============================================================================


class Database:
    pass


# ============================================================================
# Tests
# ============================================================================


def test_the_event_of_a_run_carries_the_run_id_its_spans_carry() -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    plugin = OpenTelemetryPlugin()
    plugin.tracer = provider.get_tracer("test")
    hooks = HookManager()
    hooks.register(plugin)
    injector = Injector(hooks=hooks)
    injector.register(Database, scope=Scope.TRANSIENT)

    with event_context(run_id="run-42"):
        injector.resolve(Database)
        # A caller builds the event from the identifier of the run it is in, read from the event
        # context the spans were recorded under, rather than passing its own copy of the literal.
        run_id = current_event_context()["run_id"]

    event = openlineage_run_event("COMPLETE", run_id=run_id, job_name="catalog.lineage")

    (span,) = exporter.get_finished_spans()
    assert span.attributes["di.run_id"] == run_id
    assert event["run"]["runId"] == run_id
