# Design: OpenSpec SDD Control Plane Audit Integrity

---

## Integrity Contract

The audit report is a projection, but the projection should still prove its own shape. The integrity
object checks the audit inventory for the properties that make it useful as SDD evidence:

- row ids are present and unique
- boundary classes resolve through the published boundary class set
- every row has path or command trace identity
- every row has a known coverage status
- every row explicitly disallows direct mutation from the audit surface

## Status Semantics

Integrity status is `passed` when no issues are present and `review` when one or more integrity
issues exist. The command remains read-only and returns success after writing artifacts. Integrity
issues are design-review evidence, not a replacement for existing OpenSpec validation gates.

## Rendering

JSON carries exact row references for machine consumers. Markdown renders a compact integrity
section with status, issue count, and failed check names so maintainers can notice projection-shape
debt without reading the full JSON first.
