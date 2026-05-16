# Design: pyproject-layout-repair

---

## Context

The changed-only push policy checks package pyproject layout through the SSOT formatter. The
detected drift is an ordering issue inside the internal dependency block for `di-effect-data`.

---

## Decisions

- Use `di-effect repo package layout pyproject --package di-effect-data` as the source of truth for
  the file rewrite.
- Keep dependency membership and version floors unchanged.
- Model the requirement under `package-isolation` because package metadata layout is part of the
  package boundary contract.

---

## Validation

- `di-effect repo check layout package-pyproject --package di-effect-data`
- `di-effect repo openspec official validate --changes`
- `di-effect repo openspec archive-layout --check`
