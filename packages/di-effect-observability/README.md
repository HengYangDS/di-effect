# di-effect-observability

Observability extensions for di-effect using core hooks.

Includes:
- structured logging helpers
- metrics collectors
- OpenTelemetry adapters
- system resource helpers (optional psutil)
- decorator helpers via core wrapping utilities

Optional extras:
- `stdlib`: di-effect-stdlib logging helpers (includes structlog)
- `logging`: structlog
- `metrics`: prometheus-client
- `otel`: opentelemetry-api + opentelemetry-sdk
- `resources`: psutil
- `all`: all observability extras

## Plugins
- StructuredLoggingPlugin (structlog or standard logging)
- MetricsPlugin (Prometheus)
- OpenTelemetryPlugin (tracing hooks)

OpenTelemetry plugin import path:
```
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin
```

---

## Example
```python
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.core import Injector
from di_effect_observability.logging import StructuredLoggingPlugin
from di_effect_observability.metrics import MetricsPlugin

hooks = HookManager()
hooks.register(StructuredLoggingPlugin())
hooks.register(MetricsPlugin())

injector = Injector(hooks=hooks)
```
