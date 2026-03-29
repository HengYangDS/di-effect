---
id: CHG-20260303-precommit-docs-and-gitleaks-ignore
status: accepted
owner: unassigned
date: 2026-03-03
summary: Document new pre-commit hook set (gitleaks, nbstripout, schema lint) and CI pre-commit job.
links:
  spec:
  decision:
ssot_refs: []
---

# Pre-commit docs + gitleaks ignore

---

## Summary

- Document new pre-commit hook set (gitleaks, nbstripout, schema lint) and CI pre-commit job.
- Add `.gitleaksignore` template and guidance for handling false positives.
- Note check-jsonschema + Spectral coverage in lint config docs.
- Add dedicated `gitleaks` CI jobs (GitHub Actions + GitLab) with log + JSON artifacts.
- Swap deprecated `check-byte-order-marker` hook for `fix-byte-order-marker`.
- Add local `just gitleaks` target (pre-commit scan + optional binary JSON output).

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- `docs/CONTRIBUTING.md`
- [.config/lint/README.md](../../../../.config/lint/README.md)
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
- [.gitleaksignore](../../../../.gitleaksignore)

---

## Spec Delta

- None.

---

## Risks

- gitleaks ignores could hide real secrets if fingerprints are added without review.

---

## Validation

- `python -m pre_commit run --all-files`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
