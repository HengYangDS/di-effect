# Guidelines Content

This directory is the split content behind [rules/guidelines.md](../guidelines.md). The entrypoint
owns load order; this index owns local navigation only.

---

## Contract

| Field     | Resolution                                                                                                                               |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [rules/guidelines.md](../guidelines.md), [rules/README.md](../README.md), and [system/tao.md](../../system/tao.md).                      |
| Trigger   | A reader needs to choose the right engineering-guidance subpage.                                                                         |
| Action    | Follow the navigation order, then open only the owner page needed for the decision.                                                      |
| Evidence  | `di-effect docs check governance guidelines-links` and `di-effect docs bundle-guidelines --check`.                                       |
| Stop      | Missing navigation target, duplicated ownership, stale bundle output, or a subpage that becomes a parallel policy owner instead of link. |

---

## Navigation

- [Scope and Boundary](scope_boundary.md)
- [Quick Reference](quick_reference.md)
- [Decision Lookup](decision_lookup.md)
- [Implementation Reference](implementation_reference.md)
- [Context and Rationale](context_rationale.md)
- [Advanced Topics](advanced_topics.md)
- [Quality Assurance](quality_assurance.md)
- [Document Metadata](metadata.md)
- [Appendices](appendices/README.md)

---

## Directory Rules

- Keep each surface MECE with the ownership table in [rules/guidelines.md](../guidelines.md).
- Use appendices for reference data; use owner files for decisions and stop conditions.
- Keep hierarchy shallow: H2 for owner sections, H3 only for local subcases, and no H4+ in rules.
- Generate or check the offline bundle with `di-effect docs bundle-guidelines` after content
  changes.
