# Design: Align Terminal Capsule Epoch Action

---

## Context

The capsule has already moved past current-LTS terminal stopping behavior. Once governance and
capability current-LTS slices are landed and only deferred post-LTS extraction corpus entries
remain, the capsule selects the Python 3.12 epoch transition so agents can continue with a bounded
next pack.

---

## Goals / Non-Goals

**Goals:**

- Remove contradictory terminal-posture wording from the live agent-surface contract.
- Keep the correction inside the existing `agent-surface-contracts` owner.

**Non-Goals:**

- Introduce a new coordination owner.
- Change runtime execution, provider execution, or Rust hot-path support.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The existing OpenSpec change lifecycle records and archives this spec correction.

- Repo-local extensions retained:

  - The execution capsule remains the repo-local bounded continuation surface.

- Rejected parallel workflow:

  - A separate terminal-posture capability is rejected because the scenario belongs to the existing
    bounded capsule contract.

---

## Decisions

- Patch the live spec directly and archive this change with `--skip-specs` because the spec is
  already synchronized before archive.
- Keep tests unchanged because they already assert the implemented epoch transition behavior.

---

## Risks / Trade-offs

- Spec-only changes can look less substantial: this one removes a direct contradiction with tracked
  code and tests.

---

## Migration Plan

- Update the legacy scenario wording.
- Validate OpenSpec and spec-delta checks.
- Archive the change without reapplying the already synchronized live spec.

---

## Open Questions

- None.
