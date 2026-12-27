# di-effect-governance

Governance helpers for di-effect.

---

## Semantic Planes

- `catalog`: `di_effect_governance.catalog.assets`, `di_effect_governance.catalog.core`,
  `di_effect_governance.catalog.openmetadata`
- `policy`: `di_effect_governance.policy.audit`, `di_effect_governance.policy.redaction`
- `lineage`: `di_effect_governance.lineage.openlineage`
- `runtime`: `di_effect_governance.runtime.integrations.registry`,
  `di_effect_governance.runtime.integrations.dependencies`

Shared lineage graph primitives now live in `di_effect_core.graph.lineage`. Data-map snapshot, diff,
and lineage traversal helpers live in `di_effect_data.artifacts.snapshots.data_map`; governance
keeps the audit and redaction helpers for the kit's own output and makes no access decision.

---

## Usage

```python
from di_effect_governance.policy.redaction import redact_from_metadata
```

Import explicit submodules; the package root exports no public API. No flat root forwarding modules
are retained.

---

## Optional extras

- `oidc` (`pyjwt[crypto]`, for access-token verification against a provider JWKS)
- `openlineage`
- `openmetadata` (`httpx`, for the server's REST interface)
- `all` (`oidc`, `openlineage` and `openmetadata`)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [CHANGELOG.md](../../CHANGELOG.md)
- [docs/reference/release/README.md](../../docs/reference/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md][guide-quick-reference]

[guide-quick-reference]: ../../docs/guides/reference/quick-reference.md
