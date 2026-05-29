# Design: Rules Guideline Route Projection

---

## Context

[Development Guidelines](../../../../rules/guidelines.md) is the human entrypoint for engineering
guidance. Before this change, its route and role tables duplicate facts already governed by
[agent guide contract policy][policy-agent-guide-contract], while the existing `docs auto-blocks`
mechanism can already project bounded Markdown sections from repo policy.

---

## Goals / Non-Goals

**Goals:**

- Keep guideline placement, route, and role metadata in one contract owner.
- Make entrypoint drift visible through `di-effect docs auto-blocks --check`.
- Reuse the existing policy loader and auto-block renderer.

**Non-Goals:**

- Add a rules-specific generator or registry.
- Change guideline category semantics.
- Migrate or rewrite the split guideline decision pages.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - `di-effect docs auto-blocks` for bounded documentation projections.
  - `di-effect control-plane check guide` for rules and guideline taxonomy validation.

- Rejected parallel workflow:

  - A standalone `rules` index generator is rejected because `docs auto-blocks` already owns bounded
    Markdown projection.

---

## Decisions

- Extend `agent_guide_contract.toml` with route-step and role-row metadata because it already owns
  the guideline taxonomy and bundle order.
- Render [Development Guidelines](../../../../rules/guidelines.md) route and taxonomy through
  `DOC-AUTO` blocks so prose outside the blocks stays authored while the route tables stay derived.
- Keep role surface labels in TOML as display metadata and render links centrally, avoiding Markdown
  snippets embedded in policy values.

---

## Risks / Trade-offs

- Risk: moving display labels into TOML can make the policy feel more document-shaped. Mitigation:
  only route and role identity fields move; explanatory prose remains in the entrypoint.
- Risk: auto-block table rendering may be less hand-tuned than prose. Mitigation: the generated
  output is deterministic and checked before merge.

---

## Migration Plan

- Add TOML route and role rows.
- Add renderer support and focused tests.
- Replace the hand-authored route and taxonomy tables with `DOC-AUTO` blocks.
- Run auto-block generation and guideline bundle checks.

---

## Open Questions

- None.

[policy-agent-guide-contract]: ../../../../.config/tooling/repo/agent_guide_contract.toml
