# Design: Skill Reference Trust Boundary

---

## Context

Skill references are not passive documentation. They are intentionally loaded after a skill triggers
and often contain the most specific operational steps. The portfolio scanner already reads reference
files for layout checks, but the external skill adoption trust-boundary check only evaluates the
`SKILL.md` body.

This change keeps the current portfolio model: `SKILL.md` remains the trigger and core workflow,
`references/` remains progressive detail, and `.config/tooling/repo/skill_activation_contracts.toml`
plus `.config/tooling/repo/skill_proofs.yaml` remain the routing and proof SSOT.

---

## Goals / Non-Goals

**Goals:**

- Scan bundled skill references for external skill adoption guidance without trust-boundary terms.
- Emit deterministic opportunity rows that identify the concrete reference file.
- Keep the trust-boundary vocabulary in one scanner helper.

**Non-Goals:**

- Add a separate supply-chain registry for skills.
- Execute or fetch external skill sources.
- Change skill activation routing or the current proof ledger shape.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts and the `agent-surface-contracts` live capability owner.

- Repo-local extensions retained:

  - `di-effect repo opportunity skill-scan` as the local portfolio quality scanner.
  - `.config/tooling/repo/skill_proofs.yaml` as the single behavior proof ledger.

- Rejected parallel workflow:

  - A separate `skill_supply_chain.yaml` registry is unnecessary for this issue. The invariant is
    local guidance safety, so the scanner can enforce it directly on the owning skill surfaces.

---

## Decisions

- Extend the existing `_external_skill_trust_opportunities` helper instead of creating a second
  checker. This keeps DRY vocabulary and row semantics.
- Pass a source label and path into the helper so `SKILL.md` and `references/*.md` produce the same
  issue type with precise evidence.
- Scan only bundled Markdown references under `skills/<skill>/references/*.md`; nested references
  are already rejected by the existing reference-shape check.

---

## Risks / Trade-offs

- Broader scanning can surface new findings in portfolios with zero scanner findings before this
  change. Mitigation: the row is deterministic and points to the exact file, and trust language can
  be added in the same reference.
- Keyword scanning is conservative rather than semantic. Mitigation: it enforces only explicit
  external skill source phrases and explicit trust-boundary language, matching the existing scanner
  behavior.

---

## Migration Plan

- Update the scanner helper and focused unit tests.
- Run `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- Archive the OpenSpec change after implementation validation.

---

## Open Questions

- None.
