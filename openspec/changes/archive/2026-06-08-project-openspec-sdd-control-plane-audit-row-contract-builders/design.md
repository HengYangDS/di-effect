# Design: OpenSpec SDD Control Plane Audit Row Contract Builders

---

## Contract Module

The row contract module owns:

- required base row field constants
- mutation authority text
- path row construction
- command row construction
- projection row construction
- residual row construction

The inventory module owns row selection and observation counts, but delegates row shape to the
contract module.

## Compatibility

This change preserves schema version and emitted row content. It changes the implementation source
for row shape, not the payload shape.

## Follow-Up Surface

The required-field constants are intended for subsequent integrity checks so row shape validation
does not duplicate the construction contract.
