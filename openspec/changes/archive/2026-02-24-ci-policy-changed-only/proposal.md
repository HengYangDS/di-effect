---
id: CHG-20260224-ci-policy-changed-only
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added env-controlled changed-only policy gating in CI templates.
links:
  spec:
  decision:
ssot_refs: []
---

# CI Policy Changed-Only Support

---

## Summary

- Added env-controlled changed-only policy gating in CI templates.
- Used platform base SHA variables to select diff ranges when available.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.config/ci/README.md](../../../../.config/ci/README.md)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)

---

## Spec Delta

- None.

---

## Risks

- Low: policy runs full when base SHA is missing or changed-only is disabled.

---

## Validation

- `python -m scripts.run.run_policy`
- `python -m scripts.run.run_tests --fast --no-coverage`
- `python -m pytest tests/integration/di_effect_core/test_di_flow.py --no-cov`
- `python -m pytest tests/integration/data_platform/test_data_platform_examples.py --no-cov`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
