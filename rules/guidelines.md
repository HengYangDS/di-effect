# Development Guidelines

This file is the stable interface for engineering guidance. Load only the surface needed for the
decision at hand; open appendices only for tables, commands, or compact examples.

---

## Contract

| Field     | Resolution                                                                                                                                    |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [rules/README.md](README.md), [Scope and Boundary](guidelines/scope_boundary.md), [system/tao.md](../system/tao.md), and SSOT/ADR/DEC owners. |
| Trigger   | A code, docs, config, package, API, test, command, or quality decision needs stable engineering guidance.                                     |
| Action    | Resolve placement first, apply the smallest relevant guidance surface, link to machine/SSOT owners, and remove parallel wording when touched. |
| Evidence  | Focused gates, changed-scope proof, docs guideline links, bundled guideline output, and the SSOT/runbook reference named by the decision.     |
| Stop      | Duplicate SSOT facts, prose-only exceptions, wrapper/deprecation shims, baseline resurrection, missing owner truth, or missing proof closure. |

---

## Activation Order

1. [Scope and Boundary](guidelines/scope_boundary.md): decide whether the fact belongs in rules,
   SSOT, config, or code.
1. [Quick Reference](guidelines/quick_reference.md): apply non-negotiables and gate triggers.
1. [Decision Lookup](guidelines/decision_lookup.md): choose the smallest safe design.
1. [Implementation Reference](guidelines/implementation_reference.md): apply patterns.
1. [Context and Rationale](guidelines/context_rationale.md): resolve ambiguity and preserve stable
   anchors used by ADRs/docs.
1. [Advanced Topics](guidelines/advanced_topics.md): score larger refactors and API evolution.
1. [Quality Assurance](guidelines/quality_assurance.md): verify closeout readiness.
1. [Appendices](guidelines/appendices/README.md): use maps, flags, and compact examples.

---

## Surface Ownership

| Surface                  | Owns                                                   | Does Not Own                       |
| ------------------------ | ------------------------------------------------------ | ---------------------------------- |
| Scope and boundary       | placement decision before editing                      | durable policy payloads            |
| Quick reference          | hard defaults, stop conditions, high-signal thresholds | rationale or examples              |
| Decision lookup          | decision route and gate sequence                       | full matrices or commands          |
| Implementation reference | reusable design patterns                               | project-specific path facts        |
| Context and rationale    | stable rules with durable anchors                      | volatile inventories               |
| Advanced topics          | scoring and staged refactor/API policy                 | deprecation shims                  |
| Quality assurance        | closeout gate                                          | policy exemptions                  |
| Document metadata        | metadata block shape for SSOT markdown                 | domain ownership or registry facts |
| Appendices               | reference maps and compact non-copyable examples       | new policy authority               |

---

## Extension Rules

- Tighten an existing surface before adding a file.
- Add an appendix only for data that is table-heavy, command-heavy, or example-heavy.
- Keep headings as structure, not emphasis: H2 owns decisions, H3 owns local cases, H4+ is a split
  signal.
- Do not duplicate SSOT, ADR, manifest, TOML, JSON, or schema facts; link to the owner.
- Do not add compatibility, deprecation, wrapper, or baseline guidance as a substitute for moving
  callers to the canonical owner.
- When a guideline becomes enforceable, add or update the machine check and keep this file as the
  activation pointer.

---

## Related Entry Points

- Rules root: [rules/README.md](README.md)
- Agent execution protocol: [rules/agents/agents.md](agents/agents.md)
- Active directives: [rules/agents/directives.md](agents/directives.md)
- Lint policy: [rules/lint/README.md](lint/README.md)
- SSOT root: [docs/](../docs/)
