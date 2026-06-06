# Design: OpenSpec SDD Control Plane Audit Trace Summary Consistency

---

## Trace Summary Shape

`trace_summary` is a derived object over audit rows.

It publishes:

- `row_count`: total traced rows with a known trace kind
- `trace_kinds`: counts keyed by trace kind

Known trace kinds are `path` and `command`.

## Integrity Check

The new integrity check is named `trace_summary_matches_rows`.

It reports review evidence when:

- a row declares an unknown or missing `trace_kind`
- a `path` trace row lacks `path`
- a `command` trace row lacks `command`
- the assembled trace summary differs from row-derived counts

The existing `rows_traceable` check remains responsible for the broader invariant that each row
has at least one trace identity.

## Review Semantics

Trace-kind drift changes integrity status to `review` and increments issue count. The audit command
still exits successfully because it remains a read-only evidence surface.
