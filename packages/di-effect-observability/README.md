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
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.plugins.logging import StructuredLoggingPlugin

hooks = get_global_hooks()
hooks.register(StructuredLoggingPlugin())
```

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

- [docs/operations/release/CHANGELOG.md](../../docs/operations/release/CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][ref-1]

[ref-1]: ../../docs/guides/reference/quick-reference.md
