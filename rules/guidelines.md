# Development Guidelines

Human-facing engineering guidance entrypoint. This page routes decisions; split content under
[rules/guidelines/](guidelines/) owns the details, and the taxonomy is governed by
[agent guide contract policy](../.config/tooling/repo/agent_guide_contract.toml).

---

## Contract

| Field     | Resolution                                                                                                                                                                         |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [rules/README.md](README.md), [system/tao.md](../system/tao.md), [agent guide contract policy](../.config/tooling/repo/agent_guide_contract.toml), and linked SSOT/ADR/DEC owners. |
| Trigger   | A code, docs, config, package, API, test, command, rule, or quality decision needs stable engineering guidance.                                                                    |
| Action    | Resolve placement, load the smallest relevant guideline role, link to the owning machine/SSOT surface, and remove parallel wording.                                                |
| Evidence  | `di-effect control-plane check guide`, `di-effect docs bundle-guidelines --check`, focused gates, and the owner proof named by the decision.                                       |
| Stop      | Duplicate SSOT facts, prose-only exceptions, wrapper/deprecation shims, baseline resurrection, missing owner truth, or missing proof closure.                                      |

---

## Activation Route

1. **Place**: use [Scope and Boundary](guidelines/scope_boundary.md) before editing.
1. **Decide**: use [Quick Reference](guidelines/quick_reference.md) for non-negotiables, then
   [Decision Lookup](guidelines/decision_lookup.md) for the narrowest safe path.
1. **Implement**: use [Implementation Reference](guidelines/implementation_reference.md) for code
   shape, DI, Result/Effect, and pattern selection.
1. **Interpret**: use [Context and Rationale](guidelines/context_rationale.md) only for durable
   anchors and rationale that must stay linkable from ADRs/docs.
1. **Scale**: use [Advanced Topics](guidelines/advanced_topics.md) for larger refactors and API
   evolution.
1. **Verify**: use [Quality Assurance](guidelines/quality_assurance.md) before closeout.
1. **Lookup**: use [Appendices](guidelines/appendices/README.md) for reference-only maps, commands,
   matrices, and examples.

---

## Taxonomy

| Role      | Owns                                               | Physical Surface                            | Must Not Own                                     |
| --------- | -------------------------------------------------- | ------------------------------------------- | ------------------------------------------------ |
| Entry     | decision route and extension rule                  | [rules/guidelines.md](guidelines.md)        | copied policy payloads or long-form rationale    |
| Index     | directory contents and physical placement          | [rules/guidelines/](guidelines/)            | executable rule truth                            |
| Decision  | placement, implementation, rationale, and closeout | decision pages in [guidelines](guidelines/) | table-heavy lookup data or generated inventories |
| Reference | lookup maps, command aids, examples, matrices      | [appendices](guidelines/appendices/)        | new policy authority or exception budgets        |
| Metadata  | SSOT markdown authoring shape                      | [Document Metadata](guidelines/metadata.md) | domain ownership or registry facts               |

The machine-owned path list and bundle order live in
[agent guide contract policy](../.config/tooling/repo/agent_guide_contract.toml). Do not add a
guideline file until that taxonomy has exactly one home for it.

---

## Extension Rules

- Tighten or split an existing role before adding a file.
- Add a reference appendix only for table-heavy, command-heavy, or example-heavy lookup material.
- Keep decision pages below the taxonomy size limit; move facts to SSOT or appendices when a page
  becomes a catch-all.
- Keep headings structural: H2 owns decisions, H3 owns local cases, and H4+ means the surface must
  be flattened or split.
- Do not duplicate SSOT, ADR, manifest, TOML, JSON, schema, or runbook facts; link to the owner with
  role-specific link text.
- When a guideline becomes enforceable, add or update the machine check and leave this page as the
  activation pointer.

---

## Related Entry Points

- Rules root: [rules/README.md](README.md)
- Agent execution protocol: [rules/agents/agents.md](agents/agents.md)
- Active directives: [rules/agents/directives.md](agents/directives.md)
- Lint policy: [rules/lint/README.md](lint/README.md)
- SSOT root: [docs/](../docs/)
