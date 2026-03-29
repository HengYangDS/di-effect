# Tasks: Optimize shadow git materialization

---

## Status

- State: in-progress
- Progress: 8/9 completed
- Last Updated: 2026-03-29

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the dominant remaining shadow setup cost sits in `.git/objects` transfer
  rather than in hook planning or the already-collapsed git probes.
- [x] 0.2 Route the behavior change to `proof-lane-execution` and retain a no-regression
  fallback contract.

---

## Implementation

- [x] 1.1 Split shadow git materialization into copied control metadata and reusable object
  store access.
- [x] 1.2 Resolve the source git object directory for both local-container and host-driven
  docker execution paths.
- [x] 1.3 Skip `.git/objects/**` during snapshot transfer when alternates can be written
  safely, and preserve full-copy fallback otherwise.

---

## Validation

- [x] 2.1 Add regression coverage for object-skip snapshot behavior, alternates-file
  generation, and fallback semantics.
- [x] 2.2 Run targeted `pytest --no-cov` for the updated shadow and hook execution tests.
- [x] 2.3 Run targeted `ruff check` for the touched runtime and test files.

---

## Closeout

- [ ] 3.1 Validate the active OpenSpec change and push the change to `origin/dev`.
