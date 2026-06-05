# Design: repair-openspec-profile-repeated-history-facets

---

## Context

The profile repair loop now distinguishes warning-level pressure from lower-priority maintenance
pressure:

- high-history and unused-axis warnings were removed in the previous batch;
- repeated-history candidates remain as non-warning advisory repairs;
- single-history candidates remain below the batch threshold.

Repeated-history candidates are derived evidence, not automatic truth. This batch applies only
values that repeat in archived proposal history and map cleanly to an existing capability-local
profile axis or a repeated missing axis.

---

## Decisions

- Repair repeated recommendation pressure by editing the owning capability's `capability.toml`.
- Repair repeated decision-axis pressure only where the axis repeats for the same live capability.
- Leave single-history pressure untouched so isolated historical usage stays visible.
- Preserve archived proposals unchanged.
- Keep facet vocabulary unchanged because this batch only uses existing registry axes and values.

---

## Risks / Trade-offs

- Risk: repeated historical usage can still include one-time migration artifacts. Mitigation: apply
  only values that preserve the capability's owner object and primary invariant.
- Risk: adding `consumer` or `execution` axes broadens a profile. Mitigation: add those axes only
  where repeated evidence includes both the axis and a concrete recommended value.

---

## Migration Plan

- Update the eight affected capability profiles.
- Refresh the generated taxonomy overview.
- Regenerate routing and profile-repair artifacts.
- Validate that repeated-history candidates are zero and warnings remain zero.
- Archive the OpenSpec change and close out the task worktree locally.

---

## Open Questions

- None.
