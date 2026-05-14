# Design: Decision Record Mechanism Consistency

---

## Core Shape

The decision-record family contract must cover author-facing templates, not only generated indexes
and primary record metadata. Templates are the source most likely to be copied into new records, so
their sample identifiers and body metadata order must match the runtime authoring commands.

## Metadata Order

Shared body metadata order is:

1. `Decision Makers`
1. `Status`
1. `Decision Date`
1. `Decision Version`
1. `Decision Change Date`
1. `Record Review Date`
1. `Scope`
1. `Reference map`

ADR inserts `Priority` after `Decision Makers` and `Constraints` before `Reference map`.

## Enforcement

`decision-family-symmetry` now checks each family template file for two contract points:

- sample IDs must use the real three-digit shape, such as `ADR-000` or `DEC-000`;
- the body metadata block immediately below the template H1 must match the family metadata order.

The create command emits the canonical order directly. The update command normalizes the body
metadata block during semantic updates so records touched by the guarded update path converge
without requiring a separate manual cleanup step.
