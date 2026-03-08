# Pre-commit + Spectral CI Integration

## Date

2026-03-03

---

## Summary

- Add pre-commit job to GitHub Actions and GitLab CI templates (runs `pre-commit run --all-files`).
- Add Spectral ruleset for JSON/YAML schemas (draft-07 meta-schema) and hook in pre-commit.

---

## Impacted Modules

- `.config/ci/github-actions.yml.template`
- `.config/ci/gitlab-ci.yml.template`
- `.pre-commit-config.yaml`
- `.config/lint/yaml/spectral.yaml`
- `scripts/checks/check_config_layout.py`

---

## Spec Delta

- None.

---

## Risks

- Spectral may flag invalid schemas; adjust `spectral.yaml` or per-file excludes if needed.

---

## Validation

- `python -m pre_commit run --all-files` (existing run; new hooks configured)

---

## Migration Notes

- None.
