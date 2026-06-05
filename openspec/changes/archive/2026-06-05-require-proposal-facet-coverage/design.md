# Design: require-proposal-facet-coverage

---

## Context

The dynamic facet registry now owns both allowed facet axes/values and the minimum
capability-profile coverage policy. Active SDD proposals still passed with no facet metadata, so
required context could be absent at the first routing boundary.

---

## Decisions

### Reuse Dynamic Facet Coverage Policy

The existing `[coverage]` policy in `.config/tooling/repo/openspec_dynamic_facets.toml` remains the
SSOT. Proposal validation consumes `required_axes` and `authority_axis_groups` from that policy
rather than defining proposal-local rules.

### Gate Active Changes Only

Proposal contract reading is shared by active checks and historical routing evidence. The new
coverage requirement is opt-in at the reader boundary and is enabled by active change snapshots.
Routing history can still parse archived proposals without turning historical omissions into new
failures.

### Share Coverage Axis Validation

Dynamic facet validation exposes one helper for declared-axis coverage. Capability profile
validation and active proposal validation both call that helper, so future coverage policy changes
do not fork behavior.

---

## Validation Strategy

- Unit-test the shared coverage-axis helper.
- Unit-test proposal contract behavior with coverage required and with complete coverage.
- Keep existing default proposal parsing compatible for historical consumers.
- Run active change completeness against this change as a self-check.
