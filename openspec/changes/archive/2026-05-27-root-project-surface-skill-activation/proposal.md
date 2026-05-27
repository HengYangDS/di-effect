# Proposal: Root Project Surface Skill Activation

---

## Why

Promoting `CHANGELOG.md` and `CONTRIBUTING.md` to root project surfaces created new tracked paths
that the skill activation contract did not cover. That breaks the repository rule that governed
paths resolve to an explicit skill owner before agents mutate them.

---

## What Changes

- Add root `CHANGELOG.md` and `CONTRIBUTING.md` to activation-contract required path coverage.
- Route both files to `di-effect-knowledge-surface-governance`, because they are canonical
  contributor and release-history knowledge surfaces.
- Keep repo-infrastructure coactivation available through the existing
  knowledge-surface/repo-infrastructure relation when root layout or CI policy is also touched.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=root-project-surface-skill-activation; reuse=extend;
  change=root provider documentation surfaces resolve through the skill activation contract;
  facet:surface=skills; facet:lifecycle=validation

---

## Impact

- Affected paths:

  - `.config/tooling/repo/skill_activation_contracts.toml`

- Operational risk:

  - Low. The change adds coverage for newly promoted root docs and does not introduce new skills or
    composition edges.
