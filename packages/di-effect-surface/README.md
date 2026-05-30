# di-effect-surface

Shared invocation surface contracts and transport helpers for di-effect.

---

## Semantic Planes

- `context`: `di_effect_surface.context.invocation`
- `transport`: `di_effect_surface.transport.grpc`, `di_effect_surface.transport.mcp`,
  `di_effect_surface.transport.web`

---

## Usage

```python
import di_effect_surface.context.invocation
```

Import explicit submodules; the package root exports no public API. No flat root forwarding modules
are retained.

---

## Optional extras

- `grpc`
- `mcp`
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
