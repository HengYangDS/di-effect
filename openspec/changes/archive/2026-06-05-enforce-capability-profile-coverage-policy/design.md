# Design: enforce-capability-profile-coverage-policy

---

## Context

The repository already has three related OpenSpec surfaces:

- live capability specs as normative owners;
- capability-local `capability.toml` files as routing/profile support metadata;
- `.config/tooling/repo/openspec_dynamic_facets.toml` as the dynamic facet registry.

The missing piece was an explicit policy that says which facet dimensions every capability profile
must cover.

---

## Decisions

### Keep Coverage Policy In The Facet Registry

The coverage policy belongs beside the facet axes it references. Storing `required_axes` and
`authority_axis_groups` in `.config/tooling/repo/openspec_dynamic_facets.toml` keeps one mutable
source of truth for facet vocabulary and profile coverage policy.

### Validate Policy Before Profile Use

Dynamic facet validation now checks that coverage policy axes resolve through the declared axis
registry. A misspelled required axis or authority group member fails policy loading instead of
becoming a hidden no-op.

### Use Authority Groups Instead Of A Mandatory Authority Axis

Some profiles express authority through `support_status` or `backend_boundary` rather than the
plain `authority` axis. The group model requires at least one accepted authority coverage axis while
avoiding false mandatory facets.

### Keep Profile Mutation Capability Local

The live repair is limited to `openspec/specs/agent-telemetry/capability.toml`, where
`authority = ["repo-local"]` records that telemetry coordination is repo-local profile guidance.
No central capability registry is introduced.

---

## Validation Strategy

- Unit-test dynamic facet coverage policy loading and policy validation failures.
- Unit-test capability-profile failures for missing required axes and missing authority coverage.
- Run the live `capability-profiles` OpenSpec check to prove all tracked profiles satisfy the
  policy.
- Run OpenSpec validation gates before archiving the change.
