# Proposal: Skill System Convergence Posture

## Why

The skill portfolio now has separate scanner, proof, relation, coverage, storage, and CI evidence
surfaces. Each surface can be clean, but the closeout answer to "are Phase 0 through Phase 6
converged?" still requires a human to stitch multiple reports together and remember which residual
belongs to which owner.

That is the reason the work appears to not converge: the system can prove local parts, but it does
not publish one bounded terminal posture that says whether discovery, evidence storage, proof
relations, gate layering, CI runtime, repo governance, and GitLab project governance have a known
owner and next gate.

## What Changes

- Add a derived `skill_system_convergence` object to the existing `skill-scan` report.
- Render a `Skill System Convergence` Markdown section with Phase 0 through Phase 6 family rows.
- Keep the posture derived from existing scanner, storage audit, coverage matrix, and skill-proof
  output; do not create a new skill, proof ledger, registry, or datastore.
- Add focused tests that prove storage candidates, proof residuals, and Markdown rendering remain
  MECE.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=skill-system-convergence; reuse=extend; change=skill-scan
  exposes one bounded derived convergence posture across Phase 0 through Phase 6 without creating a
  new authority layer; facet:surface=skills; facet:lifecycle=validation

## Non-Goals

- No new monolithic meta skill.
- No `orjson`, SQLite, DuckDB, Parquet, OPA/Rego, or storage migration.
- No second proof ledger beside `.config/tooling/repo/skill_proofs.toml`.
- No replacement for GitLab hosted CI observation during release closeout.

## Impact

- Agents can answer why a batch is not converged from one report section.
- Known residuals remain assigned to the smallest existing owner skill and next gate.
- Clean scan/proof output is not overstated as "perfect"; it is reported as closed for current known
  gates while open-world evolution remains evidence-driven.
