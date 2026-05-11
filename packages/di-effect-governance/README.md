# di-effect-governance

Governance helpers for di-effect.

---

## Semantic Planes

- `catalog`: `di_effect_governance.catalog.assets`, `di_effect_governance.catalog.core`,
  `di_effect_governance.catalog.datahub`
- `policy`: `di_effect_governance.policy.access`, `di_effect_governance.policy.audit`,
  `di_effect_governance.policy.redaction`
- `lineage`: `di_effect_governance.lineage.data_map`, `di_effect_governance.lineage.openlineage`
- `kernel`: `di_effect_governance.kernel.effects`
- `runtime`: `di_effect_governance.runtime.temporal.namespace`

Shared lineage graph primitives now live in `di_effect_core.graph.lineage`. Data-map snapshot, diff,
and lineage traversal helpers live in `di_effect_data.artifacts.snapshots.data_map`; governance
keeps the access, audit, and redaction view layer only.

---

## Usage

```python
from di_effect_governance.kernel.effects import plan_governance_transition
```

Import explicit submodules; the package root exports no public API. No flat root forwarding modules
are retained.

---

## Optional extras

- `datahub`
- `openlineage`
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
