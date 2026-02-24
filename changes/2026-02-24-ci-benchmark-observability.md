# CI benchmark baseline + observability quickstart

## Date

2026-02-24

---

## Summary

- Added scheduled benchmark regression gating in CI templates with baseline caching.
- Standardized pip-audit defaults in CI.
- Documented benchmark runbook entries and observability hook quickstart.

---

## Impacted Modules

- .config/ci/github-actions.yml.template
- .config/ci/gitlab-ci.yml.template
- .config/ci/README.md
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md
- packages/di-effect-observability/README.md

---

## Spec Delta

- Aligns with `specs/0005-quality-tooling-baseline.md` (benchmarks + tooling defaults).
- No new spec.

---

## Risks

- Benchmark cache key updates per run; first scheduled run seeds baseline.
- No runtime impact on core packages.

---

## Validation

- Not run (docs/template/CI changes only).

---

## Migration Notes

- For scheduled CI, ensure cache/artifact storage is enabled to retain benchmark baselines.
