# di-effect-web

Web integration helpers for di-effect.

______________________________________________________________________

## Modules

- `di_effect_web.adapters`
- `di_effect_web.scopes`

`di_effect_web.scopes` now layers ASGI/WSGI adaptation over the shared
`di_effect_surface.invocation` contract.

______________________________________________________________________

## Usage

```python
import di_effect_web.adapters
```

Import explicit submodules; the package root exports no public API.

______________________________________________________________________

## Optional extras

- None

______________________________________________________________________

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
