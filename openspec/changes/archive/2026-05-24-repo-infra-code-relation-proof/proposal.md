# Proposal: Repo Infra Code Relation Proof

---

## Why

`di-effect-repo-infrastructure-governance` owns repo baseline enforcement surfaces, including some
package and test paths that implement module-layout, governed-Python, and policy-front-door rules.
That overlap is intentional, but the proof ledger does not yet prove the common case where a repo
baseline rule change is implemented through package code and focused tests.

This change makes the owner decision explicit: when package/test edits implement repo infrastructure
governance, repo-infrastructure remains primary and code-change implementation is a supporting
workflow.

---

## What Changes

In scope:

- Add a repo-infrastructure-owned composition proof for baseline rule implementation in package/test
  surfaces.
- Add an `agent-surface-contracts` scenario for that relation proof ownership.
- Validate skill proof, skill scan, OpenSpec, docs, and changed-scope policy.

Out of scope:

- No activation contract relation changes.
- No package code, CI template, hook, or module-layout behavior changes.
- No new skill, registry, proof ledger, or per-skill eval file.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=repo-infra-code-relation-proof; reuse=extend; change=prove
  package/test implementation work remains supporting when repo infrastructure owns the baseline
  rule; facet:surface=skills

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/skill_proofs.yaml`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - The proof report should cover one additional optional relation without changing skill activation
    contract ownership.
