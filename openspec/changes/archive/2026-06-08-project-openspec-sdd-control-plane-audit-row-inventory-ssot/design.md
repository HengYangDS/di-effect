# Design: OpenSpec SDD Control Plane Audit Row Inventory SSOT

---

## Inventory Boundary

The inventory module owns:

- boundary-class metadata
- mutation authority text
- row construction helpers
- filesystem-derived row observation counts

The report module owns:

- payload assembly
- integrity wiring
- Markdown rendering

## Compatibility

This change does not alter the JSON schema version or row content. It only moves row ownership out
of the renderer so subsequent summaries and row contracts can consume the inventory directly.

## Verification

Regression coverage compares the inventory rows with the payload rows built by the report builder
for the same fixture root.
