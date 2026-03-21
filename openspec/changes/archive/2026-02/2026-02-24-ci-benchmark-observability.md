---
id: CHG-20260224-ci-benchmark-observability
status: accepted
owner: unassigned
date: 2026-02-24
summary: Added scheduled benchmark regression gating in CI templates with baseline caching.
links:
  spec: openspec/specs/active/0005-quality-tooling-baseline.md
  decision:
ssot_refs: []
---

# CI benchmark baseline + observability quickstart

## Summary

- Added scheduled benchmark regression gating in CI templates with baseline caching.
- Standardized pip-audit defaults in CI.
- Documented benchmark runbook entries and observability hook quickstart.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- .config/ci/github-actions.yml.template
- .config/ci/gitlab-ci.yml.template
- .config/ci/README.md
- docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md
- packages/di-effect-observability/README.md

---

## Spec Delta

- Aligns with `openspec/specs/active/0005-quality-tooling-baseline.md` (benchmarks + tooling defaults).
- No new spec.

---

## Risks

- Benchmark cache key updates per run; first scheduled run seeds baseline.
- No runtime impact on core packages.

---

## Validation

- Not run (docs/template/CI changes only).

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- For scheduled CI, ensure cache/artifact storage is enabled to retain benchmark baselines.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
