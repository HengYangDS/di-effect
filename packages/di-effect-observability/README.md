# di-effect-observability

Observability extensions for di-effect.

---

## Semantic Planes

- `plugins`: `di_effect_observability.plugins.manifest_checks`,
  `di_effect_observability.plugins.manifest`, `di_effect_observability.plugins.logging`,
  `di_effect_observability.plugins.metrics`, `di_effect_observability.plugins.opentelemetry`
- `runtime`: `di_effect_observability.runtime.decorators`,
  `di_effect_observability.runtime.formatters`, `di_effect_observability.runtime.resources`

---

## Usage

```python
import di_effect_observability.plugins.manifest_checks
```

Import explicit submodules; the package root exports no public API. No flat root forwarding modules
are retained.

---

## Quickstart

```python
from di_effect_core.hooks.core import HookManager
from di_effect_core.injector.variants.core import Injector
from di_effect_observability.plugins.logging import StructuredLoggingPlugin

hooks = HookManager()
hooks.register(StructuredLoggingPlugin())
injector = Injector(hooks=hooks)
```

Register a plugin on the hook manager that you give to the injector it observes;
`AsyncInjector(hooks=hooks)` takes one the same way, and `injector.hooks` returns it.

Install `di-effect-observability[logging]` (or `di-effect-observability[stdlib]`) to enable
structured logging dependencies; otherwise the plugin falls back to stdlib logging.

---

## Optional extras

- `logging`
- `metrics`
- `otel`
- `resources`
- `stdlib`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [CHANGELOG.md](../../CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][guide-quick-reference]

[guide-quick-reference]: ../../docs/guides/reference/quick-reference.md
