# Quality Assurance

Closeout gate for design, code, docs, and rules changes. Failed items block closeout unless the
variance is represented in governed policy data.

---

## Contract

| Field     | Resolution                                                                                                                     |
| --------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Authority | [rules/guidelines.md](../guidelines.md), [runbook registry](../../docs/guides/reference/runbook-registry.md), and SSOT gates.  |
| Trigger   | Merge, handoff, refactor closeout, rule-surface change, public API change, or proof claim.                                     |
| Action    | Prove each affected surface with the narrowest sufficient gate, then record evidence and unresolved risks explicitly.          |
| Evidence  | Gate output, coverage/lint/type results, bundle/link checks for rules, and machine-followable evidence paths.                  |
| Stop      | Missing proof closure, policy variance outside governed data, recreated debt baselines, untested critical path, or stale docs. |

---

## Closeout Gate

### Usage

Use this gate before merge, handoff, or refactor closeout. Fix failed items before claiming closure.

### Design

- [ ] The changed surface has one semantic owner.
- [ ] New abstractions have at least three real call sites or remove a current duplicated owner.
- [ ] Public APIs have explicit typing, Result/Effect contracts where applicable, and DI markers at
  boundaries.
- [ ] Compatibility behavior lives only in approved compatibility boundaries.
- [ ] Performance work has profiling evidence and a trigger.

### Architecture

- [ ] Data flow is documented in SSOT as at most five ordered steps or one diagram.
- [ ] A feature change touches no more than two semantic modules, or the same change includes a
  split/refactor plan.
- [ ] Module boundaries match
  [Module Split Strategy](context_rationale.md#module-split-strategy-cohesion-first).
- [ ] No package-root shim, alias shell, or forwarding layer remains as closure debt.

### Testing

- [ ] Unit tests are deterministic and do not require external services.
- [ ] Coverage is >= 95% line and >= 90% branch for business logic.
- [ ] Critical paths are 100% covered.
- [ ] Mocks/stubs are limited to external boundaries.
- [ ] Test names or docstrings state the behavior under test.

### Code Quality

- [ ] [RUN-95](../../docs/guides/reference/runbook-registry.md#code-quality-local) layout check
  passes.
- [ ] CCN \<= 10 for touched functions.
- [ ] Library modules have no import-time side effects.
- [ ] Public APIs meet docstring requirements.
- [ ] Modules over the soft threshold are split or actively being split in the same change.

### Rule Surface

- [ ] New or changed rules name authority, trigger, action, evidence, and stop condition.
- [ ] Rule changes link to machine owners instead of copying their payloads.
- [ ] Deleted baselines/allowlists/exemptions are not recreated.
- [ ] Offline guideline bundle and guideline link checks are run when guideline content changes.

---

## Maturity Path

### Stages

1. Foundation: validate behavior quickly with concrete code and clear tests.
1. Robustness: split by semantic owner when duplication or coupling appears.
1. Scalability: add registries, manifests, and automated gates only when they remove real
   coordination or validation cost.

### Migration Trigger

Move to the next stage when current friction appears in gates, repeated manual fixes, or more than
two semantic owners for one concern.
