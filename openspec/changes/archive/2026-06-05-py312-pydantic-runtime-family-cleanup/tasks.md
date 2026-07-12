# Tasks: py312-pydantic-runtime-family-cleanup

---

## Status

- State: archived
- Progress: 4/4 completed
- Last Updated: 2026-06-05

---

## Implementation

- [x] Rename active optional Pydantic runtime-family policy values away from `versioned-pydantic`.
- [x] Update active gates to require neutral `pydantic` family naming and keep version-floor proof.
- [x] Preserve retired split-artifact rejection for `optional-pydantic-versioned` and
  `optional-pydantic-versioned`.

---

## Validation

- [x] Run focused optional dependency, CI runtime policy, OpenSpec, and residue checks.
