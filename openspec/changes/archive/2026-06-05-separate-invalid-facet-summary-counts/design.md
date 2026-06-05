# Design: separate-invalid-facet-summary-counts

---

## Context

The routing snapshot already builds residual governance with:

- `residual_governance.archive_facet_metadata.active_invalid_facet_entries`
- `residual_governance.archive_facet_metadata.archived_invalid_facet_entries`

The top-level summary has only `invalid_facet_entries`, which represents the total. This is useful
for inventory but weak as a health signal because archived diagnostics are intentionally preserved.

---

## Approach

Derive the lifecycle split from the same invalid facet entries used by residual governance:

- `active_invalid_facet_entries`: entries whose `state` is active.
- `archived_invalid_facet_entries`: entries whose `state` is not active.
- `invalid_facet_entries`: total entries, retained for compatibility.

Render all three semantics without changing the lower-detail `Facet Issues` table. The table remains
the diagnostic inventory; the header becomes the health-oriented summary.

---

## Compatibility

This is additive for JSON consumers. Existing readers of `summary.invalid_facet_entries` keep seeing
the total. New readers can use `summary.active_invalid_facet_entries` to determine active repair
pressure and `summary.archived_invalid_facet_entries` to track preserved archive diagnostics.
