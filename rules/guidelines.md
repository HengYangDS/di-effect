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

<!-- DOC-AUTO: guideline_activation_route -->

| Step          | Load                                                                                                                 | Use When                                                             |
| ------------- | -------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| **Place**     | [Scope and Boundary](guidelines/decision/scope-boundary.md)                                                          | Before editing a governed surface.                                   |
| **Decide**    | [Quick Reference](guidelines/decision/quick-reference.md), [Decision Lookup](guidelines/decision/decision-lookup.md) | Choose non-negotiables and the narrowest safe path.                  |
| **Implement** | [Implementation Reference](guidelines/decision/implementation-reference.md)                                          | Shape code, DI, Result/Effect, and pattern choices.                  |
| **Interpret** | [Context and Rationale](guidelines/decision/context-rationale.md)                                                    | Read durable anchors and rationale that must remain linkable.        |
| **Scale**     | [Advanced Topics](guidelines/decision/advanced-topics.md)                                                            | Plan larger refactors and API evolution.                             |
| **Verify**    | [Quality Assurance](guidelines/decision/quality-assurance.md)                                                        | Close proof gaps before closeout.                                    |
| **Lookup**    | [Full Decision Matrix Reference](guidelines/reference/full-decision-matrix-reference.md)                             | Find reference-only routing when the decision pages are too compact. |

<!-- /DOC-AUTO -->

---

## Taxonomy

<!-- DOC-AUTO: guideline_taxonomy -->

| Role      | Owns                                               | Physical Surface                                              | Must Not Own                                     |
| --------- | -------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------ |
| Entry     | decision route and extension rule                  | [Development Guidelines](guidelines.md)                       | copied policy payloads or long-form rationale    |
| Index     | directory contents and physical placement          | [Guidelines Index](guidelines/)                               | executable rule truth                            |
| Decision  | placement, implementation, rationale, and closeout | [decision pages](guidelines/decision/)                        | table-heavy lookup data or generated inventories |
| Reference | lookup maps, command aids, examples, and matrices  | [reference pages](guidelines/reference/)                      | new policy authority or exception budgets        |
| Metadata  | SSOT markdown authoring shape                      | [Document Metadata](guidelines/metadata/document-metadata.md) | domain ownership or registry facts               |

<!-- /DOC-AUTO -->

The machine-owned path list and bundle order live in
[agent guide contract policy](../.config/tooling/repo/agent_guide_contract.toml). Do not add a
guideline file until that taxonomy has exactly one home for it.

---

## Extension Rules

- Tighten or split an existing role before adding a file.
- Add a reference page only for table-heavy, command-heavy, or example-heavy lookup material.
- Keep decision pages below the taxonomy size limit; move facts to SSOT or reference pages when a
  page becomes a catch-all.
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
- Active directives: [rules/agents/directives/active.md](agents/directives/active.md)
- Lint policy: [rules/lint/README.md](lint/README.md)
- SSOT root: [docs/](../docs/)
