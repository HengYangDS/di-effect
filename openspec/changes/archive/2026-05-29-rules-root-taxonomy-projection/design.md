# Design: Rules Root Taxonomy Projection

---

## Context

`rules/README.md` is the human execution interface for the rule system. The closed shape behind that
interface already lives partly in `.config/tooling/repo/agent_guide_contract.toml`, but several
tables remain authored directly in Markdown. That creates a small second-maintenance point for
taxonomy data without adding judgment value.

---

## Goals / Non-Goals

**Goals:**

- Make rules-root closed lookup rows derive from the existing agent guide contract policy.
- Reuse the existing docs auto-block mechanism instead of introducing a rules-specific generator.
- Preserve `rules/README.md` as the authored explanation of why the rule system exists and how to
  apply it.

**Non-Goals:**

- Do not move first-principles, Tao alignment, coordination, or change-discipline prose into TOML.
- Do not introduce a new policy engine, registry, or OpenSpec capability.
- Do not alter skill activation or rule ownership semantics outside this projection boundary.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official validate <change> --strict`
  - `di-effect repo openspec official archive <change> --yes`

- Repo-local extensions retained:

  - `.config/tooling/repo/agent_guide_contract.toml` as the guide contract owner.
  - `di-effect docs auto-blocks` as the bounded Markdown projection runtime.
  - `di-effect control-plane check guide` as the guide contract gate.

- Rejected parallel workflow:

  - A standalone rules-root renderer or registry is rejected because the existing auto-block runtime
    and guide contract already own this projection family.

---

## Decisions

- Extend the existing `agent_guide_contract.toml` row model rather than creating another rules
  taxonomy file. This keeps one owner for guide/rules closed rows.
- Add renderer blocks for rules-root taxonomy only where the data is closed and mechanically
  checkable. Authored judgment remains in Markdown.
- Keep the live capability owner as `agent-surface-contracts` because this is an agent/rules surface
  contract, not a new document-governance capability.

---

## Risks / Trade-offs

- Risk: Too much prose could be pushed into TOML. Mitigation: only closed tables/lists move;
  explanatory rule prose stays authored.
- Risk: Multiple auto-blocks in one document could drift independently. Mitigation: each block is
  registered in the existing docs governance policy and validated by the shared auto-block check.

---

## Migration Plan

- Add structured row metadata to the guide contract policy.
- Render the existing Markdown tables from those rows.
- Validate auto-block drift, guide contract policy loading, docs fast checks, and focused unit
  tests.
- Archive the OpenSpec change so the live capability spec records the new projection requirement.

---

## Open Questions

- None.
