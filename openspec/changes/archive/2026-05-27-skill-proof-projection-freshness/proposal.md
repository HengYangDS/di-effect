# Proposal: Surface Stale Skill Proof Projections

---

## Why

`skill-proof --check` detects stale local proof projections, but agents often read
`var/artifacts/skills/proof_report.md` as a compact starting point. Because `var/**` is ignored, a
primary checkout can be clean while that local projection still reflects an older tracked proof
ledger. That creates a misleading local truth surface even though the canonical ledger and proof
runner are correct.

The smallest repair is not a new skill, store, or proof format. `skill-scan` already owns skill
opportunity discovery, so it should surface stale existing proof projections as a portfolio
opportunity when those local files exist.

---

## What Changes

In scope:

- Compare existing local `skill-proof` JSON and Markdown projections with the current computed proof
  report while building skill opportunities.
- Emit a `stale_skill_proof_projection` row owned by `di-effect-skill-portfolio-governance` when an
  existing local proof projection is stale.
- Keep missing ignored proof projections silent so fresh checkouts are not penalized.

Out of scope:

- Changing `skill_proofs.toml` format.
- Replacing append-only JSONL evidence streams.
- Adding a new skill, registry, or long-lived artifact authority.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-proof-projection-freshness; reuse=extend; change=surface
  stale local skill-proof projections as existing skill portfolio opportunities; invariant=canonical
  proof ledger and proof runner remain the source of skill proof truth; reason=ignored local
  projections can otherwise mislead agents reading compact reports; facet:surface=skills;
  facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_proof_runner.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risks:

  - Existing local stale `var/artifacts/skills/proof_report.*` files may make `skill-scan --check`
    report artifact drift until `di-effect repo opportunity skill-proof` refreshes them.
  - Fresh clones without local proof projections remain unaffected.
