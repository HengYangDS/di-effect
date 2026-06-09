# Design: py312-pydantic-runtime-family-cleanup

---

## Boundary

The active optional Pydantic surface is a single `pydantic` runtime family. Version safety belongs
to the requirement floor, lockfile checks, and validator requirement, not to a split identity family
name.

The cleanup keeps `retired_group_stems` as the explicit negative guard for generated
`optional-pydantic-versioned` and `optional-pydantic-versioned` artifacts. That field describes forbidden historical
outputs, so it is evidence and enforcement rather than active runtime identity.

---

## Non-Goals

- Do not rewrite archived OpenSpec history or release history.
- Do not remove negative-control tests that prove retired split artifacts fail.
- Do not promote Pydantic from optional integration dependency to mandatory runtime dependency.
