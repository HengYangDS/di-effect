# di-effect-observability

Observability extensions for di-effect.

---

## Modules

- `di_effect_observability.contracts`
- `di_effect_observability.decorators`
- `di_effect_observability.formatters`
- `di_effect_observability.logging`
- `di_effect_observability.manifest`
- `di_effect_observability.metrics`
- `di_effect_observability.plugins`
- `di_effect_observability.resources`

---

## Usage

```python
import di_effect_observability.contracts
```

Import explicit submodules; the package root exports no public API.

---

## Quickstart

```python
from di_effect_core.hooks.core import get_global_hooks
from di_effect_observability.logging import StructuredLoggingPlugin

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

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
