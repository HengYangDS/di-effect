# di-effect-surface

Shared invocation surface contracts for di-effect.

______________________________________________________________________

## Modules

- `di_effect_surface.invocation`

`di-effect-api.grpc` and `di-effect-web.scopes` are now thin transport shells
over this package.

______________________________________________________________________

## Usage

```python
from di_effect_surface.invocation import InvocationContext
from di_effect_surface.invocation import invocation_context_scope
```

Import explicit submodules; the package root exports no public API.

______________________________________________________________________

## Optional extras

- None

______________________________________________________________________

## Docs

- [docs/README.md](../../docs/README.md)
- [ADR-041](../../docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
