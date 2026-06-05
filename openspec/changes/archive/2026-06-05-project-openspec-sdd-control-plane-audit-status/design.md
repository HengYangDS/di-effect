# Design: OpenSpec SDD Control Plane Audit Status

---

## Status Semantics

The audit remains a projection, so status values describe review posture rather than command exit
policy:

- `covered`: the row's expected trace surface is available or intentionally idle
- `gap`: a required trace surface is missing from the checkout
- `review`: the row is residual evidence that requires human acceptance before mutation

Active changes are intentionally idle when no active change directories exist. That state is
covered, not a gap. Residual rows are always review evidence because the audit is not allowed to
rewrite archives, live specs, profiles, or dynamic facet policy.

## Counting

The top-level summary and each boundary class summary count rows by status. JSON retains all rows;
Markdown shows the same status beside trace and mutation authority so a human reviewer can scan the
audit without losing machine semantics.

## Enforcement Boundary

The control-plane audit does not fail because of `gap` or `review` rows. Existing commands continue
to enforce their own contracts:

- change completeness
- spec deltas
- live spec diff
- capability profiles
- taxonomy check
- artifact paths
- archive layout
- official OpenSpec validation
