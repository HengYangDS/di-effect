# Pre-commit docs + gitleaks ignore

## Date

2026-03-03

---

## Summary

- Document new pre-commit hook set (gitleaks, nbstripout, schema lint) and CI pre-commit job.
- Add `.gitleaksignore` template and guidance for handling false positives.
- Note check-jsonschema + Spectral coverage in lint config docs.
- Add dedicated `gitleaks` CI jobs (GitHub Actions + GitLab) with log + JSON artifacts.
- Swap deprecated `check-byte-order-marker` hook for `fix-byte-order-marker`.
- Add local `just gitleaks` target (pre-commit scan + optional binary JSON output).

---

## Impacted Modules

- `docs/CONTRIBUTING.md`
- `.config/lint/README.md`
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
- `.gitleaksignore`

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

## Migration Notes

- None.
