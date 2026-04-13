# Hooks and Plugin System

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Reference map**: [Implementation Reference](../implementation-reference.md)
- **Back**: [Implementation Reference](../implementation-reference.md)
- **Document Series**: 03 Implementation Guide (Part 4/5)
- **Previous**: [Utility Implementations](utility-implementations.md)
- **Next**: [Testing and Acceptance Standards](testing-and-acceptance-standards.md)
- **Reading Time**: 25 minutes

## Document Notes

This document is Part 4 of the 03 series and focuses on **extension mechanisms**:

- **Hooks system**: Pluggy-based, event envelope + encoder hooks, sampler + fast-path
- **OpenTelemetry plugin**: event-driven observability integration (extension-only)

**Key ADRs applied**:

- ADR-011: Observability Strategy
- ADR-027: Hook Contracts and Event Taxonomy
- ADR-015: Optional OpenTelemetry Integration

______________________________________________________________________

## Table of Contents

1. [hooks.py](#hookspy) - hook system (ADR-027)
1. [plugins/opentelemetry.py](#pluginsopentelemetrypy---extension-only) - telemetry plugin
   (ADR-015, extension-only, di-effect-observability)

______________________________________________________________________

## hooks.py

> **Section Goal**: Implement the plugin hook system using Pluggy, define HookSpecs and HookManager,
> and support dependency resolution, Computation execution, and Scope lifecycle extension points.

**ADR-027**: Hook system (Pluggy-based, event envelope)

```python
"""Hooks - plugin hook system (ADR-027)."""

from typing import Any
import pluggy

from di_effect_core.events.envelope import EventEnvelope

# Hook markers
hookspec = pluggy.HookspecMarker("di_effect_core")
hookimpl = pluggy.HookimplMarker("di_effect_core")


class HookSpecs:
    """Hook specifications for extensions."""

    @hookspec
    def on_event(self, event: EventEnvelope):
        """Handle a standardized event envelope."""
        pass

    @hookspec
    def encode(self, obj: Any, obj_type: type):
        """Custom encoder used by serde.safe_encode."""
        pass
```

Continued (HookManager):

```python
import pluggy
from typing import Any, Callable, Optional
from di_effect_core.hooks.core import HookSpecs
from di_effect_core.events.envelope import EventEnvelope


class HookManager:
    """Hook manager.

    Usage:
        hooks = HookManager()
        hooks.register(MetricsPlugin())
        hooks.emit_event(dependency_event(...))
    """

    def __init__(
        self, sampler: Optional[Callable[[EventEnvelope], bool]] = None
    ) -> None:
        self.pm = pluggy.PluginManager("di_effect_core")
        self.pm.add_hookspecs(HookSpecs)
        self._sampler = sampler

    def register(self, plugin: Any) -> None:
        self.pm.register(plugin)
        try:
            if hasattr(plugin, "setup"):
                plugin.setup()
        except Exception:
            self.pm.unregister(plugin)

    def unregister(self, plugin: Any) -> None:
        try:
            if hasattr(plugin, "teardown"):
                plugin.teardown()
        finally:
            self.pm.unregister(plugin)

    def emit_event(self, event: EventEnvelope) -> None:
        if self._sampler is not None:
            try:
                if not self._sampler(event):
                    return
            except Exception:
                return
        self.call_hook("on_event", event=event)

    def call_hook(self, hook_name: str, **kwargs: Any) -> None:
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return
        for impl in hook.get_hookimpls():
            try:
                impl.function(**kwargs)
            except Exception:
                continue

    def call_hook_collect(self, hook_name: str, **kwargs: Any) -> list:
        hook = getattr(self.pm.hook, hook_name, None)
        if hook is None:
            return []
        results = []
        for impl in hook.get_hookimpls():
            try:
                result = impl.function(**kwargs)
            except Exception:
                continue
            if result is not None:
                results.append(result)
        return results

    def has_listeners(self) -> bool:
        if self._sampler is not None:
            return True
        try:
            return bool(self.pm.get_plugins())
        except Exception:
            return True
```

______________________________________________________________________

## Global HookManager (optional, for global hooks)

```python
_global_hooks: Optional[HookManager] = None


def get_global_hooks() -> HookManager:
    """Get global HookManager."""
    global _global_hooks
    if _global_hooks is None:
        _global_hooks = HookManager()
    return _global_hooks
```

**Lifecycle + resilience**:

- `register()` validates plugin manifests and calls optional `setup()`; failures unregister the
  plugin.
- `unregister()` calls optional `teardown()` before removing the plugin.
- Hook handler exceptions are isolated per handler; one bad plugin does not block the rest.

**Event taxonomy (core emits)**:

- `di.resolve.start`, `di.resolve.end`, `di.resolve.error`
- `di.computation.start`, `di.computation.end`
- `di.plan.compile`, `di.plan.run` (includes plan_id + dependency counts)
- `di.scope.enter`, `di.scope.exit`
- `di.optional.resolve`

**Event context reuse**:

- When emitting related events, reuse a mutable context dict (via `event_context_map(...)` or by
  passing the same dict to `build_event`) so plugins can attach state across start/end/error flows.

**Plugin manifests**:

- Core helper: `di_effect_core.hooks.plugins.Manifest` + `manifest_schema_json()` for CI and
  tooling.
- Observability plugins can still expose `manifest()` returning `PluginManifest` (capabilities +
  event coverage).
- Contract helper: `di_effect_observability.contracts.assert_manifest(plugin)` (extension layer).

Example:

```python
from di_effect_core.hooks.plugins import Manifest


class MyPlugin:
    def manifest(self) -> Manifest:
        return Manifest(
            name="custom.plugin",
            plugin_type="observability",
            capabilities=("hooks.on_event",),
            events=("di.*",),
        )
```

**Serialization hook**:

- `serde.safe_encode()` calls `HookManager.call_hook_collect('encode', ...)`.
- The first non-None result wins; exceptions are swallowed.
- Use for custom JSON-safe encoding of domain objects.

**Performance note**:

- `Injector` uses `HookManager.has_listeners()` to short-circuit event emission on hot paths.

______________________________________________________________________

## plugins/opentelemetry.py - extension-only

> **Location**:
> [`packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py`](../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py) (extension
> package).
>
> **Section Goal**: Implement the OpenTelemetry plugin for distributed tracing (traces), metrics,
> slow dependency detection, and error tracking to support production observability (extension-only,
> di-effect-observability).
>
> **Note**: This plugin lives in the `di-effect-observability` extension package. Core does not
> depend on OpenTelemetry.

**ADR-015**: OpenTelemetry event-driven implementation

```python
"""OpenTelemetry Plugin (ADR-015: optional plugin)."""

from typing import Any

from di_effect_core.hooks.core import hookimpl


class OpenTelemetryPlugin:
    """OpenTelemetry integration plugin.

    Features:
    - Distributed tracing (Traces)
    - Performance metrics (Metrics)
    - Slow dependency detection
    - Error tracking

    ADR-015: Optional plugin, does not affect core runtime.

    Usage:
        from di_effect_core.hooks.core import get_global_hooks
        from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

        plugin = OpenTelemetryPlugin(service_name='my-service', slow_threshold_ms=100)
        get_global_hooks().register(plugin)
    """

    def __init__(
        self,
        service_name: str = "di-effect-core",
        slow_threshold_ms: float = 100.0,
        enabled: bool = True,
    ) -> None:
        self.service_name = service_name
        self.slow_threshold_ms = slow_threshold_ms
        self.enabled = enabled
        self._handlers = {
            "di.resolve.start": self._handle_resolve_start,
            "di.resolve.end": self._handle_resolve_end,
            "di.resolve.error": self._handle_resolve_error,
            "di.computation.start": self._handle_computation_start,
            "di.computation.end": self._handle_computation_end,
            "di.scope.enter": self._handle_scope_enter,
            "di.scope.exit": self._handle_scope_exit,
        }

    @hookimpl
    def on_event(self, event) -> Any:
        if not self.enabled:
            return
        handler = self._handlers.get(event.name)
        if handler is not None:
            handler(event)
```

Usage:

```python
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.opentelemetry import OpenTelemetryPlugin

hooks = get_global_hooks()
hooks.register(OpenTelemetryPlugin(service_name="my-service", slow_threshold_ms=100))
```

**Notes**:

- Implemented in `di-effect-observability` and loaded only when optional OpenTelemetry deps are
  present.
- Handles events by name; see
  [`packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py`](../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py) for full
  mapping.

______________________________________________________________________

## Code Statistics

Key module entrypoints:

- [`hooks/core.py`](../../../packages/di-effect-core/src/di_effect_core/hooks/core.py)
- [`hooks/plugins.py`](../../../packages/di-effect-core/src/di_effect_core/hooks/plugins.py)
- [`plugins/opentelemetry.py`](../../../packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py)

```text
Module Path Purpose
hooks/core.py Hook system (Pluggy)
hooks/plugins.py Plugin helpers
packages/di-effect-observability/src/di_effect_observability/plugins/opentelemetry.py OpenTelemetry integration (extension-only)
Line counts are tracked via `python -m scripts.checks.check_doc_metrics`.
```

______________________________________________________________________

## Test Coverage Requirements

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
  Tests["tests/"] --> Unit["unit/"]
  Unit --> Core["di_effect_core"]
  Core --> TestHooks["test_hooks.py"]
  Core --> TestPlugins["test_plugins.py"]
  Unit --> Obs["di_effect_obs"]
  Obs --> TestOtel["test_otel.py"]
  Obs --> TestMetrics["test_metrics.py"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Tests,Unit,Core,TestHooks,TestPlugins,Obs,TestOtel,TestMetrics step
```

Note: `di_effect_obs` maps to `di_effect_observability`; `test_otel.py` maps to
`test_opentelemetry.py`.

Coverage target: Line >=95%, Branch >=90% Critical paths: 100% Failure path coverage: >80%

______________________________________________________________________

## Next Steps

Read [Testing and Acceptance Standards](testing-and-acceptance-standards.md) for:

- Failure scenario testing (P1-5)
- Performance checks (P1-6)
- Completeness checks (ADR coverage, code stats)
