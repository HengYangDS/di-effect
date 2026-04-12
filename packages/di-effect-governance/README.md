# di-effect-governance

Governance helpers for di-effect.

---

## Modules

- `di_effect_governance.access`
- `di_effect_governance.assets`
- `di_effect_governance.audit`
- `di_effect_governance.catalog`
- `di_effect_governance.data_map`
- `di_effect_governance.datahub`
- `di_effect_governance.openlineage`
- `di_effect_governance.redaction`

Shared lineage graph primitives now live in `di_effect_core.graph.lineage`.

---

## Usage

```python
import di_effect_governance.access
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `datahub`
- `openlineage`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
