# Tasks: Canonicalize tooling runtime surfaces

---

## Status

- State: in-progress
- Progress: 8/9 completed
- Last Updated: 2026-03-29

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm shared repo runtime logic was still being owned by `scripts.*` helper modules.
- [x] 0.2 Route the change to `runtime-boundary-loading`, `runtime-readiness`, and
  `proof-baseline`.

---

## Implementation

- [x] 1.1 Move shared Docker autonomy runtime behavior into canonical package-owned repo modules.
- [x] 1.2 Move GitLab validation runtime, external quality tool catalog/advisory planning, and
  quality inventory coverage/rendering into canonical package-owned repo modules.
- [x] 1.3 Thin the affected script entrypoints to Typer orchestration surfaces and delete obsolete
  script-local shared helper modules.

---

## Validation

- [x] 2.1 Add or update unit coverage for the new package-owned runtime and proof helpers.
- [x] 2.2 Run targeted `ruff check`, module layout, and script-private-access validation on the
  touched runtime and proof surfaces.
- [x] 2.3 Regenerate `docs/_generated/quality_tooling_inventory.md` and verify the inventory check.

---

## Closeout

- [ ] 3.1 Validate the active OpenSpec change, complete the protected commit, and push to
  `origin/dev`.
