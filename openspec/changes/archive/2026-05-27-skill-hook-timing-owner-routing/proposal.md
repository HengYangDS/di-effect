# Proposal: Skill Hook Timing Owner Routing

---

## Why

Route unresolved hook timing budget overruns to the existing quality-gate skill owner instead of the
skill-portfolio meta-skill owner.

On 2026-05-27, `skill-scan` reported live pre-commit/pre-push timing budget overruns as
`meta_skill_evidence:evaluate` owned by `di-effect-skill-portfolio-governance`. That overstates the
semantic subject. A hook timing overrun is first a quality-gate feedback-loop residual; it is not a
new-skill discovery gap unless the evidence also names a skill routing, proof, or discovery failure.

This creates a growth bias: normal gate performance evidence can look like skill-system work and
therefore encourage unnecessary meta-skill churn.

---

## What Changes

- Keep hook timing telemetry bounded and structured.
- Preserve compact policy timing source detail.
- Route live hook timing residuals to `di-effect-quality-gate-triage` as existing-skill evidence.
- Keep generic skill discovery text and explicit meta-skill markers on the portfolio owner.

---

## Non-Goals

- No new skill.
- No new evidence storage backend.
- No new parser dependency.
- No timing budget relaxation.

---

## Reuse

`extend`: reuse the existing hook timing parser, existing-skill opportunity category, and
`di-effect-quality-gate-triage` owner.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-opportunity-evidence-routing; reuse=extend; change=route
  hook timing residuals to the quality-gate owner; invariant=existing-owner residuals route to their
  existing skill owner; reason=hook timing residuals are quality-gate feedback-loop evidence, not
  meta-skill evidence; facet:surface=skills; facet:lifecycle=validation

---

## Impact

- Affected paths:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/skill_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_hook_timing_evidence.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/test_skill_evidence.py`
  - `.config/tooling/repo/skill_proofs.toml`
  - `skills/di-effect-quality-gate-triage/references/quality_gate_triage_reference.md`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`

- Operational risk:

  - Low. The change redirects an existing evidence category to a more precise owner and does not add
    a new skill or storage surface.
