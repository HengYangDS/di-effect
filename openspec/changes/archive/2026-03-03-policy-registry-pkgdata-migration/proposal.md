---
id: CHG-20260303-policy-registry-pkgdata-migration
status: accepted
owner: unassigned
date: 2026-03-03
summary: Migrated policy registry payload files from code-adjacent path:.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-03 Policy Registry `pkgdata` Migration

---

## Summary

- Migrated policy registry payload files from code-adjacent path:

  - `di_effect_data/policy/registry.toml`
  - `di_effect_data/policy/registry.json`

- To package-data path:

  - `di_effect_data/pkgdata/policy/registry.toml`
  - `di_effect_data/pkgdata/policy/registry.json`

- Updated policy registry loader to read packaged TOML from
  `files('di_effect_data').joinpath('pkgdata', 'policy', 'registry.toml')`.

- Updated JSON export script output path to the new `pkgdata` location.
- Updated format-selection allowlist metadata and synchronized guide tables.
- Rewrote SSOT docs and planning/ADR references to the new registry path.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- None.

---

## Risks

- None.

---

## Validation

- Existing registry loader behavior preserved for explicit custom path overrides.
- Generated JSON export remains deterministic and unchanged in content.

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
