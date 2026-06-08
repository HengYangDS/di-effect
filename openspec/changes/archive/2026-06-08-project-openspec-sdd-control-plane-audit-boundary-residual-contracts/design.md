# Design: OpenSpec SDD Control Plane Audit Boundary Residual Contracts

---

## Boundary Rationale

Every audit row publishes `boundary_rationale`. Inventory rows use the owning boundary-class
description as the row rationale so the row and boundary summary stay aligned.

Integrity treats missing rationale as review evidence through `boundary_rationale_present`.

## Residual Combinations

Residual token validation remains split into:

- token membership for `residual_disposition`
- token membership for `resolution_channel`
- disposition/channel combination compatibility

Known combinations are centralized with residual constants. The audit remains read-only:
incompatible
combinations produce integrity review evidence and do not mutate residual rows.
