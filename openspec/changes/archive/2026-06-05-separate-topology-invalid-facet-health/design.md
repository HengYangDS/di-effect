# Design: separate-topology-invalid-facet-health

---

## Context

Topology health is the compact health view in routing-signal artifacts. The prior payload used the
total invalid facet count in `resolution_issue_counts.invalid_facet_entries`. That total includes
archived proposal history, which residual governance intentionally preserves rather than repairs.

---

## Approach

Use the same lifecycle classification as routing summary and residual governance:

- `active_invalid_facet_entries`: entries from active proposals.
- `archived_invalid_facet_entries`: entries from archived proposals.
- `invalid_facet_entries`: total inventory, preserved for compatibility.

Markdown should lead with active repair pressure and include archived inventory in the same line so
humans can see why the total is not zero.

---

## Compatibility

The JSON change is additive. Existing readers of
`topology_health.resolution_issue_counts.invalid_facet_entries` still receive total inventory. New
readers can use `active_invalid_facet_entries` when they need current topology health pressure.
