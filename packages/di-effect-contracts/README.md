# di-effect-contracts

Provider-neutral declarations and normalization contracts for di-effect.

---

## Modules

- `di_effect_contracts.events`
- `di_effect_contracts.repo.chronicle.rows`
- `di_effect_contracts.repo.events.lease`
- `di_effect_contracts.repo.events.rows`
- `di_effect_contracts.repo.governance.kernel.errors`
- `di_effect_contracts.repo.governance.kernel.intents`
- `di_effect_contracts.repo.governance.kernel.normalization`
- `di_effect_contracts.repo.governance.kernel.outcomes`
- `di_effect_contracts.repo.governance.kernel.plans`
- `di_effect_contracts.repo.governance.kernel.subjects`
- `di_effect_contracts.repo.metadata.task_kernel`
- `di_effect_contracts.repo.tasks.acceptance`
- `di_effect_contracts.repo.transitions.contract.build`
- `di_effect_contracts.repo.transitions.contract.fields`
- `di_effect_contracts.repo.transitions.contract.normalization`
- `di_effect_contracts.repo.transitions.contract.queries`
- `di_effect_contracts.repo.transitions.capsule.build`
- `di_effect_contracts.repo.transitions.capsule.fields`
- `di_effect_contracts.repo.transitions.capsule.normalization`
- `di_effect_contracts.repo.transitions.capsule.queries`

---

## Usage

```python
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- None

---

## Release history

- [docs/operations/release/CHANGELOG.md](../../docs/operations/release/CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [ADR-041][ref-1]

[ref-1]: ../../docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
