# di-effect-adapters

Provider-neutral adapter lifecycle primitives for di-effect.

______________________________________________________________________

## Modules

- `di_effect_adapters.object_store`
- `di_effect_adapters.pool`

`di-effect-db` and `di-effect-cloud` remain staging hosts for provider-specific
residue, but shared adapter primitives now land here first.

______________________________________________________________________

## Usage

```python
from di_effect_adapters.pool import ResourcePool
from di_effect_adapters.pool import normalize_keepalive
from di_effect_adapters.pool import normalize_pool_size
from di_effect_adapters.object_store import parse_object_store_uri
```

Import explicit submodules; the package root exports no public API.

______________________________________________________________________

## Optional extras

- None

______________________________________________________________________

## Docs

- [docs/README.md](../../docs/README.md)
- [ADR-041](../../docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
