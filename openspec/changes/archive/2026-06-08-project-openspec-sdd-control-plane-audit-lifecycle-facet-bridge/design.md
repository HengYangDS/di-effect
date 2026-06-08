# Design: OpenSpec SDD Control Plane Audit Lifecycle Facet Bridge

---

## Row Bridge Metadata

Each audit row publishes:

- `lifecycle_stage`: the audit lifecycle role covered by the row
- `facet_dimensions`: the OpenSpec facet dimensions represented by the row

Inventory derives these values from boundary class assignment. This keeps the bridge evidence
row-derived and avoids adding another hand-maintained source of truth.

## Bridge Summary

`bridge_summary` is derived from rows and publishes:

- `row_count`
- `lifecycle_stages`
- `facet_dimensions`

Integrity recomputes the bridge summary and reports mismatches as review evidence.
