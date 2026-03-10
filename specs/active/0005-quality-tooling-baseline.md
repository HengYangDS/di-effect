---
id: SPEC-0005-quality-tooling-baseline
status: accepted
owner: unassigned
date: 2026-03-08
summary: Raise coverage for diagnostics, error context handling, path scanning, and law helpers.
links:
  decision: decisions/active/0005-spec-tooling-speckit.md
  change: changes/archive/2026-02/2026-02-24-ci-benchmark-observability.md
ssot_refs: []
---

# Quality Tooling Baseline

## Summary

- Raise coverage for diagnostics, error context handling, path scanning, and law helpers.

---

## Context

The repo relies on a mix of run scripts and quality gates. Recent failures showed that subprocesses
can miss the repo PYTHONPATH, and performance baselines are not captured consistently. We want a
minimal, repo-local baseline that standardizes test coverage hotspots, subprocess environment
wiring, and benchmark capture without changing core runtime behavior.

---

## Goals

- Raise coverage for diagnostics, error context handling, path scanning, and law helpers.
- Ensure run scripts that spawn Python subprocesses apply the repo PYTHONPATH.
- Provide a standard benchmark runner that writes to `var/benchmarks/latest.json`.
- Keep all new artifacts under `var/` and reuse existing runbook patterns.

---

## Non-Goals

- Change core runtime behavior or dependency boundaries.
- Introduce new top-level directories or external services.

---

## Scope

- Unit tests for diagnostics, exceptions, path scanning, and law helpers.
- Run scripts that spawn Python subprocesses (`run_doc_checks_fast`, `run_architecture_graphs`,
  `run_daily_snapshots`).
- Benchmark runner script and runbook entry.

---

## Interfaces

- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_architecture_graphs`
- `python -m scripts.run.run_daily_snapshots`
- `python -m scripts.run.run_benchmarks` (new)

---

## Data Contracts

- Benchmarks write to `var/benchmarks/latest.json` by default.
- Benchmarks should not write outside `var/`.

---

## Alternatives

- No alternative was promoted to an accepted design record.

---

## Constraints

- Follow SSOT runbook registry and repo layout guidance.
- Do not introduce new top-level directories.
- Keep subprocess environment wiring explicit via `apply_pythonpath`.
- Bench runner clears pytest addopts to avoid default benchmark-disable and coverage flags.

---

## Risks

- Minimal; changes are test-only or tooling defaults.

---

## Acceptance Criteria

- Validation steps in `Validation` pass and satisfy the defined goals.

---

## Validation

- `python -m scripts.run.run_tests --no-coverage --no-report --skip-registry-sync --`
  `tests/unit/di_effect_core/test_diagnostics.py` `tests/unit/di_effect_core/test_exceptions.py`
  `tests/unit/di_effect_stdlib/test_io_path_scan.py` `tests/unit/di_effect_test/test_laws.py`
- `python -m scripts.run.run_doc_checks_fast --paths docs/README.md` (optional)
- `python -m scripts.run.run_benchmarks` (optional)

---

## Rollout

- Add runbook entry and announce the benchmark runner in release notes.
- Consider enabling the benchmark runner in scheduled CI only.

---

## Open Questions

- None.

---

## SpecKit Checkpoints

- Intake: capture context, goals, non-goals, and constraints.
- Shape: define scope, interfaces, data contracts, and risks.
- Validate: document validation steps and rollout checks.
- Deliver: record changes and update decisions or ADRs as needed.
