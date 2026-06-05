# Design: OpenSpec SDD Control Plane Audit Residual Summary

---

## Summary Shape

`residual_summary` is a derived object built from rows classified as `residual_signal`.

It publishes:

- `row_count`: total residual review rows
- `dispositions`: counts keyed by residual disposition token
- `resolution_channels`: counts keyed by resolution channel token

The top-level `summary` remains a compact count surface and only carries scalar metadata:
`residual_disposition_count` and `resolution_channel_count`.

## Rendering

Markdown renders `## Residual Summary` after integrity and before boundary-class sections. The
section contains one table for disposition counts and one for resolution-channel counts.

## Boundary

Residual summary is a read-only projection over the audit rows. It does not redefine the row-level
disposition vocabulary and does not repair or clear residual evidence.
