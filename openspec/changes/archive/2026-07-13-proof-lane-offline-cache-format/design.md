# Design: Normalize Offline Pre-Commit Cache Requirement Layout

---

## Context

The live proof-lane specification must remain formatter-valid when any part of it changes. The
formatter's canonical structure keeps requirements before reference definitions; the old placement
of one retained requirement after references becomes a changed-scope diff when normalized.

---

## Goals / Non-Goals

**Goals:**

- Keep the existing offline-cache contract byte-for-byte equivalent in requirement and scenario
  meaning while normalizing its structural position.
- Give the live-spec-diff guard a direct, single-owner delta.

**Non-Goals:**

- Do not alter pipeline behavior, cache state names, or command interfaces.
- Do not create a secondary documentation or formatting authority.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The official change, validation, and archive lifecycle.

- Repo-local extensions retained:

  - The canonical repository Markdown formatter and live-spec-diff guard.

- Rejected parallel workflow:

  - A formatter exception or ignored diff would hide structural drift instead of preserving one
    canonical specification layout.

---

## Decisions

- Keep `proof-lane-execution` as the sole capability owner because the requirement governs proof
  lane behavior even though this change preserves its semantics.
- Copy the complete retained requirement into a modified delta so the structural live-spec diff is
  explicit and auditable.

---

## Risks / Trade-offs

- The change adds a small archival record for a behavior-preserving normalization. This is less
  costly than weakening the changed-scope spec guard or preserving a noncanonical layout.

---

## Migration Plan

- Validate the existing formatted live spec against this delta.
- Archive through the official lifecycle without further live-spec mutation.

---

## Open Questions

- None.
