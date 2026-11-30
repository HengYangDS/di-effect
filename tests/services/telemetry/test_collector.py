"""Service test of the OpenTelemetry plugin: one run's spans and metrics through a real Collector."""

# ============================================================================
# Imports
# ============================================================================

import json
import time
import uuid
from pathlib import Path

from opentelemetry import metrics
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

from di_effect_core.events.context import event_context
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.core import Injector
from di_effect_core.markers.injection import Inject
from di_effect_core.registry.scope import Scope
from di_effect_governance.lineage.openlineage import openlineage_dataset
from di_effect_governance.lineage.openlineage import openlineage_run_event
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

# ============================================================================
# Test Data
# ============================================================================

FILE_WAIT_S = 30


class Database:
    pass


class Service:
    def __init__(self, database: Inject[Database]) -> None:
        self.database = database


# ============================================================================
# Private Helpers
# ============================================================================


def _records(output: Path, key: str) -> list[dict]:
    """Return the OTLP JSON records of one kind in the lines that the Collector has finished writing."""
    if not output.exists():
        return []
    # The text after the last newline is a line still being written.
    lines = output.read_text(encoding="utf-8").split("\n")[:-1]
    records = [json.loads(line) for line in lines if line.strip()]
    return [record for record in records if key in record]


def _spans(output: Path) -> list[dict]:
    return [
        span
        for record in _records(output, "resourceSpans")
        for resource in record["resourceSpans"]
        for scope in resource["scopeSpans"]
        for span in scope["spans"]
    ]


def _metric_names(output: Path) -> set[str]:
    return {
        metric["name"]
        for record in _records(output, "resourceMetrics")
        for resource in record["resourceMetrics"]
        for scope in resource["scopeMetrics"]
        for metric in scope["metrics"]
    }


def _attributes(span: dict) -> dict[str, object]:
    return {item["key"]: next(iter(item["value"].values())) for item in span.get("attributes", [])}


# ============================================================================
# Tests
# ============================================================================


def test_the_spans_of_a_run_carry_the_run_id_of_its_lineage_event(
    collector: tuple[str, Path],
) -> None:
    url, output = collector
    resource = Resource.create({"service.name": "di-effect-services"})
    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(
        SimpleSpanProcessor(OTLPSpanExporter(endpoint=f"{url}/v1/traces"))
    )
    reader = PeriodicExportingMetricReader(OTLPMetricExporter(endpoint=f"{url}/v1/metrics"))
    meter_provider = MeterProvider(resource=resource, metric_readers=[reader])
    trace.set_tracer_provider(tracer_provider)
    metrics.set_meter_provider(meter_provider)
    hooks = HookManager()
    hooks.register(OpenTelemetryPlugin(service_name="di-effect-services"))
    injector = Injector(hooks=hooks)
    injector.register(Database, scope=Scope.TRANSIENT)
    injector.register(Service, scope=Scope.TRANSIENT)
    run_id = str(uuid.uuid4())

    with event_context(run_id=run_id):
        injector.resolve(Service)
    event = openlineage_run_event(
        "COMPLETE",
        run_id=run_id,
        job_name="service_test.telemetry",
        outputs=[openlineage_dataset("file", "/tmp/service.json")],
    )
    tracer_provider.force_flush()
    meter_provider.force_flush()

    deadline = time.monotonic() + FILE_WAIT_S
    while time.monotonic() < deadline and (
        len(_spans(output)) < 2 or "di.resolve.count" not in _metric_names(output)
    ):
        time.sleep(0.5)
    tracer_provider.shutdown()
    meter_provider.shutdown()

    spans = {span["name"]: span for span in _spans(output)}
    resolutions = [span for name, span in spans.items() if name.startswith("di.resolve.")]
    assert len(resolutions) == 2
    assert {_attributes(span)["di.run_id"] for span in resolutions} == {event["run"]["runId"]}
    (child,) = [span for span in resolutions if span.get("parentSpanId")]
    (parent,) = [span for span in resolutions if not span.get("parentSpanId")]
    assert child["parentSpanId"] == parent["spanId"]
    assert child["traceId"] == parent["traceId"]
    assert "di.resolve.count" in _metric_names(output)
