---
id: CHG-20260303-precommit-spectral-ci
status: accepted
owner: unassigned
date: 2026-03-03
summary: Add pre-commit job to GitHub Actions and GitLab CI templates (runs `pre-commit run --all-files`).
links:
  spec:
  decision:
ssot_refs: []
---

# Pre-commit + Spectral CI Integration

---

## Summary

- Add pre-commit job to GitHub Actions and GitLab CI templates (runs `pre-commit run --all-files`).
- Add Spectral ruleset for JSON/YAML schemas (draft-07 meta-schema) and hook in pre-commit.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [.config/lint/yaml/spectral.yaml](../../../../.config/lint/yaml/spectral.yaml)
- [scripts/checks/check_config_layout.py](../../../../scripts/checks/check_config_layout.py)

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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
