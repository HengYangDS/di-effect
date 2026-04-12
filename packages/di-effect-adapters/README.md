# di-effect-adapters

Provider-neutral adapter lifecycle primitives for di-effect.

<<<<<<< HEAD
---

## Modules

- `di_effect_adapters.object_store`
- `di_effect_adapters.pool`

`di-effect-db` and `di-effect-cloud` remain staging hosts for provider-specific
residue, but shared adapter primitives now land here first.

---

## Usage

```python
from di_effect_adapters.pool import ResourcePool
from di_effect_adapters.pool import normalize_keepalive
from di_effect_adapters.pool import normalize_pool_size
from di_effect_adapters.object_store import parse_object_store_uri
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- None

---
||||||| cdf0a5b61
---

## Modules

- `di_effect_adapters.object_store`
- `di_effect_adapters.pool`

`di-effect-db` and `di-effect-cloud` remain staging hosts for provider-specific
residue, but shared adapter primitives now land here first.

---

## Usage

```python
from di_effect_adapters.pool import ResourcePool
from di_effect_adapters.pool import normalize_keepalive
from di_effect_adapters.pool import normalize_pool_size
from di_effect_adapters.object_store import parse_object_store_uri
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- None

---
>>>>>>> dev

---
## Docs

- [docs/README.md](../../docs/README.md)
- [ADR-041](../../docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
