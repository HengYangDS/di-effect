# Glossary

Reference-only vocabulary. Terms here clarify language; owner pages and SSOT decide rules.

---

## Contract

| Field     | Resolution                                                                                                                     |
| --------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Authority | [Development Guidelines](../../guidelines.md), [Rules System](../../README.md), and the linked owner for each term.            |
| Trigger   | A reader needs a stable term meaning while reading rules, docs, gates, or package guidance.                                    |
| Action    | Use definitions as reference-only language aids and resolve obligations through linked owner pages.                            |
| Evidence  | Guideline link check, bundle check, and the owning SSOT/ADR/DEC reference for terms that imply policy.                         |
| Stop      | Glossary text creating a rule, term meaning diverging from owner truth, stale link, or policy interpretation without evidence. |

---

- **ADR**: [Architecture Decision Record](../../../docs/decisions/adr/README.md); a short document
  capturing a key decision, rationale, and consequences.
- **Artifact root**: The `var/` tree where all generated outputs and tool state must live; see
  [Artifact Paths](artifact-paths.md).
- **Python-portability boundary**: The repository authority for active Python runtime floors,
  admitted portability imports, and syntax constraints; callers must not version-check directly; see
  [ADR-032 Python Portability Boundary][adr-python-portability].
- **DI**: Dependency Injection; components declare dependencies and an injector provides them.
- **DRY**: Don't Repeat Yourself; eliminate redundant knowledge and duplicated logic.
- **Gate**: A required check or policy that must pass before merge/release.
- **MECE**: Mutually Exclusive, Collectively Exhaustive; categories must not overlap and must fully
  cover the domain.
- **Runbook**: A canonical, versioned set of commands for repeatable ops and verification; see the
  [Runbook Registry](../../../docs/guides/reference/runbook-registry.md).
- **SSOT**: Single Source of Truth; one authoritative place for a fact or policy; see
  [Docs Index](../../../docs/README.md).
- **TypeVar registry**: The central registry for shared TypeVars to prevent redefinition and drift;
  see [`packages/di-effect-core/src/di_effect_core/types.py`][registry-typevars].

[adr-python-portability]: ../../../docs/decisions/adr/accepted/adr-032-python-portability-boundary.md
[registry-typevars]: ../../../packages/di-effect-core/src/di_effect_core/types.py
