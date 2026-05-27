# Proposal: Knowledge Infrastructure Relation Proof

---

## Why

`skill-proof` reports one remaining uncovered optional relation:
`di-effect-knowledge-surface-governance` with `di-effect-repo-infrastructure-governance`. The
relation is allowed by the activation contract and hinted by skill prose, but it has no
primary-owned behavior proof for root project-presentation work that crosses governed documentation
and repository infrastructure boundaries.

This is a small but real mechanism gap. Root README, CHANGELOG, CONTRIBUTING, license, and GitLab
project-facing surfaces can easily blur document authority with repository baseline mechanics. The
activation system should prove that boundary explicitly rather than rely on prose memory.

---

## What Changes

In scope:

- Add a focused composition proof for knowledge-surface primary work that uses repo infrastructure
  governance as support for root/project-surface mechanics.
- Add a corresponding agent-surface-contract scenario so future relation proofs preserve the same
  ownership boundary.
- Validate and archive the OpenSpec change after local proof artifacts are clean.

Out of scope:

- Renaming skills or changing activation-contract ownership.
- Adding a new skill, registry, proof format, or external policy engine.
- Changing root README, CHANGELOG, CONTRIBUTING, license, GitLab settings, or CI behavior in this
  batch.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=knowledge-infra-relation-proof; reuse=extend; change=prove the
  knowledge-surface/repo-infrastructure coactivation boundary with primary-owned composition
  evidence; facet:lifecycle=activation; facet:surface=skills; facet:consumer=agent;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.toml`
  - `openspec/changes/knowledge-infra-relation-proof/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Relation coverage should move from 30/31 to 31/31 without changing activation ownership.
  - The change is proof-ledger only; rollback removes the proof case and archived scenario.
