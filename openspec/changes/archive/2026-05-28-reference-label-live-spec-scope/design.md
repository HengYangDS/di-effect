# Design: Reference Label Live Spec Scope

---

## Context

`di-effect docs check content reference-labels` already implements the semantic label rule and skips
archive path segments. The defect was its default target resolver: no explicit paths meant `docs/`,
so live OpenSpec specs were outside the automatic proof lane.

Manual execution against `openspec/specs`, or against the repository root, exposed live
`([source][ref-*])` findings in `proof-baseline` and `proof-lane-execution`.

---

## Decision

Reuse the existing checker and cache key. Change only its default root from `docs/` to the
repository root so the same text rule governs all live Markdown selected by the shared repo path
scanner.

The existing archive skip remains the historical boundary. That keeps archive records immutable
unless a separate change intentionally rewrites them.

---

## Scope Boundary

- This change does not introduce a rules engine, policy dialect, or OpenSpec-specific checker.
- This change does not change explicit path behavior; callers can still pass a narrow path list.
- Generated/runtime directories remain excluded by the existing repo path scanner skip set.

---

## Validation

- Focused unit tests prove default selection catches live Markdown outside `docs/` and still skips
  archive paths.
- The default `reference-labels` command must pass with no explicit paths after live spec labels are
  migrated.
- OpenSpec archive closeout must prove the new document-lifecycle scenario is merged into the live
  spec.
