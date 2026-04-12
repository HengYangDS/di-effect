# di-effect-api

API integration helpers for di-effect.

______________________________________________________________________

## Modules

- `di_effect_api.grpc`
- `di_effect_api.mcp`

`di_effect_api.grpc` now layers transport-specific gRPC helpers over the shared
`di_effect_surface.invocation` contract.

______________________________________________________________________

## Usage

```python
import di_effect_api.grpc
```

Import explicit submodules; the package root exports no public API.

______________________________________________________________________

## Optional extras

- `grpc`
- `mcp`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

______________________________________________________________________

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
