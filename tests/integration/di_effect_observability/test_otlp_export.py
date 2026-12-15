"""The plugin's spans and metrics through OTLP: a receiver the test starts itself."""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
import sys
from pathlib import Path

from opentelemetry.proto.collector.metrics.v1.metrics_service_pb2 import ExportMetricsServiceRequest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest
from opentelemetry.proto.trace.v1.trace_pb2 import Span

# ============================================================================
# Test Data
# ============================================================================

TIMEOUT = 120
RUN_ID = "run-9"
# The application: it receives OTLP over HTTP, writes each body to the directory it is given, and
# resolves a dependency inside a run and a scope once the exporters point at that receiver.
APPLICATION = '''
"""Export one run's telemetry to an OTLP receiver and write what it receives."""

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler
from http.server import ThreadingHTTPServer
from pathlib import Path

from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

output = Path(sys.argv[1])
plugin = OpenTelemetryPlugin(service_name="telemetry-acceptance")


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        kind = self.path.rsplit("/", 1)[-1]
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        (output / f"{kind}-{len(list(output.glob(f'{kind}-*.bin')))}.bin").write_bytes(body)
        self.send_response(200)
        self.send_header("Content-Type", "application/x-protobuf")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args: object) -> None:
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
threading.Thread(target=server.serve_forever, daemon=True).start()
endpoint = f"http://127.0.0.1:{server.server_address[1]}"

from opentelemetry import metrics
from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

resource = Resource.create({"service.name": "telemetry-acceptance"})
traces = TracerProvider(resource=resource)
traces.add_span_processor(SimpleSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")))
meters = MeterProvider(
    resource=resource,
    metric_readers=[
        PeriodicExportingMetricReader(OTLPMetricExporter(endpoint=f"{endpoint}/v1/metrics"))
    ],
)
trace.set_tracer_provider(traces)
metrics.set_meter_provider(meters)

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
with event_context(run_id=sys.argv[2]), injector.scope():
    injector.resolve(Service)
traces.force_flush()
meters.force_flush()

deadline = time.monotonic() + 20
while time.monotonic() < deadline and not any(output.glob("metrics-*.bin")):
    time.sleep(0.1)
traces.shutdown()
meters.shutdown()
server.shutdown()
print(json.dumps({"files": sorted(path.name for path in output.iterdir())}))
'''

# ============================================================================
# Private Helpers
# ============================================================================


def _spans(body: bytes) -> list[Span]:
    """Return the spans a traces body carries."""
    request = ExportTraceServiceRequest()
    request.ParseFromString(body)
    return [
        span
        for resource in request.resource_spans
        for scope in resource.scope_spans
        for span in scope.spans
    ]


def _attribute(span: Span, key: str) -> str:
    """Return one string attribute of a span."""
    for item in span.attributes:
        if item.key == key:
            return item.value.string_value
    raise AssertionError(f"{span.name} carries no {key}")


def _metric_names(body: bytes) -> set[str]:
    """Return the metric names a metrics body carries."""
    request = ExportMetricsServiceRequest()
    request.ParseFromString(body)
    return {
        metric.name
        for resource in request.resource_metrics
        for scope in resource.scope_metrics
        for metric in scope.metrics
    }


# ============================================================================
# Tests
# ============================================================================


def test_the_plugin_exports_its_spans_and_metrics_to_an_otlp_receiver(tmp_path: Path) -> None:
    received = tmp_path / "received"
    received.mkdir()
    script = tmp_path / "application.py"
    script.write_text(APPLICATION, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-I", "-B", str(script), str(received), RUN_ID],
        check=False,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        cwd=tmp_path,
    )

    assert result.returncode == 0, result.stderr
    files = json.loads(result.stdout)["files"]
    assert sorted({name.split("-")[0] for name in files}) == ["metrics", "traces"]
    spans = [
        span for path in sorted(received.glob("traces-*.bin")) for span in _spans(path.read_bytes())
    ]
    resolutions = [span for span in spans if span.name.startswith("di.resolve.")]
    assert sorted(span.name for span in resolutions) == [
        "di.resolve.Database",
        "di.resolve.Service",
    ]
    assert {_attribute(span, "di.run_id") for span in resolutions} == {RUN_ID}
    metrics = {
        name
        for path in sorted(received.glob("metrics-*.bin"))
        for name in _metric_names(path.read_bytes())
    }
    assert {"di.resolve.count", "di.resolve.duration"} <= metrics
