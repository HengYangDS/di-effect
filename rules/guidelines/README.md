# Guidelines Index

Physical index for the split content behind [Development Guidelines](../guidelines.md). The
entrypoint owns activation order; this directory owns placement clarity.

---

## Contract

| Field     | Resolution                                                                                                                                                                                     |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../guidelines.md), [Rules System](../README.md), [Tao](../../system/tao.md), and [agent guide contract policy](../../.config/tooling/repo/agent_guide_contract.toml). |
| Trigger   | A maintainer needs to place, move, or load a guideline document.                                                                                                                               |
| Action    | Keep each document in exactly one taxonomy role and derive bundle order from the tracked policy.                                                                                               |
| Evidence  | `di-effect control-plane check guide`, `di-effect docs bundle-guidelines --check`, and docs fast checks.                                                                                       |
| Stop      | Duplicate entrypoints, catch-all decision pages, unclassified guideline files, or appendix text becoming policy truth.                                                                         |

---

## Contents

| Role      | Documents                                                                                                                                                                                                                                                                                                       |
| --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Decision  | [Scope and Boundary](scope_boundary.md), [Quick Reference](quick_reference.md), [Decision Lookup](decision_lookup.md), [Implementation Reference](implementation_reference.md), [Context and Rationale](context_rationale.md), [Advanced Topics](advanced_topics.md), [Quality Assurance](quality_assurance.md) |
| Metadata  | [Document Metadata](metadata.md)                                                                                                                                                                                                                                                                                |
| Reference | [Appendices](appendices/README.md)                                                                                                                                                                                                                                                                              |

---

## Directory Rules

- [Development Guidelines](../guidelines.md) is the only guidelines entrypoint.
- [Guidelines Index](README.md) and [Appendices](appendices/README.md) are indexes, not rule owners.
- Decision pages must stay MECE and below the configured line limit.
- Appendices must contain the `reference-only` role in their `Contract` section.
- Bundle source order comes from [agent guide contract policy][policy-agent-guide-contract], not
  Python-only constants.

[policy-agent-guide-contract]: ../../.config/tooling/repo/agent_guide_contract.toml
