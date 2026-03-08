# CI Policy Changed-Only Support

## Date

2026-02-24

---

## Summary

- Added env-controlled changed-only policy gating in CI templates.
- Used platform base SHA variables to select diff ranges when available.

---

## Impacted Modules

- `.config/ci/README.md`
- `.config/ci/github-actions.yml.template`
- `.config/ci/gitlab-ci.yml.template`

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

## Migration Notes

- None.
