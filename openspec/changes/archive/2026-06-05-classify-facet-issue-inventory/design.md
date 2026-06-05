# Design: classify-facet-issue-inventory

---

## Context

`facet_issues` is the detailed invalid facet metadata list in routing-signal JSON. Each row already
contains `state`, so consumers can infer active versus archived lifecycle status. The missing piece
is an adjacent inventory object that makes the lifecycle split explicit and a Markdown projection
that uses inventory language.

---

## Approach

Add `facet_issue_inventory` beside `facet_issues`:

- `active_invalid_facet_entries`
- `archived_invalid_facet_entries`
- `invalid_facet_entries`
- `detail_key`
- `handling`

The counts reuse the same lifecycle helper as summary, topology health, and residual governance.
Markdown keeps rendering the detailed list, but the section heading and row text describe whether
each item is active repair pressure or archived diagnostic inventory.

---

## Compatibility

This is additive for JSON. Existing consumers of `facet_issues` keep the same list shape. New
consumers can read `facet_issue_inventory` before deciding whether entries are active repair work or
preserved archive diagnostics.
