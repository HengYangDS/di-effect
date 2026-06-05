# Design: repair-openspec-profile-single-history-facets

---

## Context

OpenSpec profile repair reports only single-history candidates:

- high-history candidates are zero;
- repeated-history candidates are zero;
- unused-axis candidates are zero;
- warnings are zero.

Single-history pressure is derived evidence, not automatic truth. This batch applies semantic
review before mutation: a profile update is allowed only when the candidate's axis or value fits
the live capability owner object, primary invariant, routing question, and tracked facet
vocabulary.

---

## Decisions

- Repair accepted single-history recommendation pressure in the owning capability's
  `capability.toml`.
- Repair accepted single-history decision-axis pressure only when the axis is stable routing
  metadata for that capability.
- Preserve archived proposals unchanged.
- Keep dynamic facet vocabulary unchanged because all accepted candidates use existing registry
  axes and values.
- Do not introduce a central matrix; capability-local profiles remain the only mutable profile SSOT.

---

## Risks / Trade-offs

- Risk: single historical usage can reflect an unusual change rather than stable routing metadata.
  Mitigation: accept only candidates that preserve the live capability owner object and primary
  invariant.
- Risk: adding broad axes such as `execution` can make a profile less selective. Mitigation: add
  those axes only when the capability's own invariant naturally depends on execution location.
- Risk: eliminating the advisory queue can hide subsequent taxonomy drift. Mitigation: the routing
  signals and profile-repair commands remain available and warning counts stay explicit.

---

## Migration Plan

- Update the affected capability profiles.
- Refresh the generated taxonomy overview.
- Regenerate routing and profile-repair artifacts.
- Validate that warnings remain zero and accepted single-history candidates are removed.
- Archive the OpenSpec change and close out the task worktree locally.

---

## Open Questions

- None.
