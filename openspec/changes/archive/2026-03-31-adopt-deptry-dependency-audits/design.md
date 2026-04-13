# Design: Adopt deptry-backed dependency audits for governed packages

______________________________________________________________________

## Context

This repository already carries strong custom governance around dependency declarations:
consistency, floors, optional extras, contracts, and lockfiles. What it still lacks is a mature
backend that proves package runtime imports line up with those declarations.

`deptry` is the deepest match among the pending tool-first backends because:

1. the repository is a Python monorepo with governed `packages/*/pyproject.toml` surfaces;
1. the missing invariant is package dependency hygiene, which `deptry` is built to check; and
1. the other pending tools (`semgrep`, `jscpd`) would require a broader semantic rollout and
   larger noise-budget negotiation first.

Initial evaluation showed that naked `deptry` rollout would produce false positives in this repo:

- `DEP002` is noisy because several package APIs intentionally use dynamic imports or capability
  extras that are not always statically imported; and
- `DEP005` is noisy in a Python 3.12 execution environment when packages intentionally declare
  backports for Python 3.6 support.

At the same time, `deptry` immediately exposed high-value findings:

- `PyYAML` is a missing direct dependency for `di-effect-tooling`; and
- `duckdb` in `di-effect-tooling.repo.env` is an intentional optional backend with graceful
  fallback, which should be governed as a bounded waiver rather than forced into runtime deps.

______________________________________________________________________

## Decisions

1. Adopt `deptry` now, but only for stable signal classes: `DEP001`, `DEP003`, and `DEP004`.
1. Centralize repo-specific rollout policy in tracked TOML rather than scattering `[tool.deptry]`
   fragments across every package.
1. Execute `deptry` per package so waivers remain package-scoped and changed-only selection stays
   cheap.
1. Preserve repo-native reporting by consuming `deptry` JSON output and rendering one aggregated
   failure summary through the existing CLI presentation layer.
1. Treat intentional optional backend imports as bounded per-package rule waivers in the central
   deptry policy instead of silently weakening global rules.
1. Remove the `deptry` entry from the `tool-first` central exception once a canonical runner is
   wired and producing active backend evidence.

______________________________________________________________________

## Rejected Alternatives

- Enable every deptry rule immediately:
  rejected because current repository semantics would create known false positives and erode trust
  in the gate.
- Add `duckdb` as an unconditional runtime dependency of `di-effect-tooling`:
  rejected because the current code path intentionally degrades when `duckdb` is unavailable.
- Store deptry configuration separately inside every package `pyproject.toml`:
  rejected because the repository’s governance model prefers one tracked repo policy surface for
  shared tooling semantics.

______________________________________________________________________

## Verification

- `python -m pytest --no-cov tests/unit/di_effect_tooling/test_deptry_policy.py tests/unit/scripts/test_run_deptry.py tests/unit/scripts/test_generate_quality_tool_inventory.py tests/unit/scripts/test_check_config_layout.py tests/unit/scripts/test_run_policy_steps_contracts.py tests/unit/scripts/test_run_policy_steps_scope.py`
- `python -m ruff check packages/di-effect-tooling/src/di_effect_tooling/repo/deptry_policy.py packages/di-effect-tooling/src/di_effect_tooling/lint/_gate_policy_sections.py packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py scripts/run/run_deptry.py tests/unit/di_effect_tooling/test_deptry_policy.py tests/unit/scripts/test_run_deptry.py tests/unit/scripts/test_generate_quality_tool_inventory.py tests/unit/scripts/test_check_config_layout.py tests/unit/scripts/test_run_policy_steps_contracts.py tests/unit/scripts/test_run_policy_steps_scope.py`
- `python -m scripts.generate.generate_dev_requirements --check`
- `python -m scripts.generate.generate_quality_tool_inventory --check`
- `python -m scripts.generate.generate_governance_mapping --check`
- `python -m scripts.checks.check_config_layout`
- `python -m scripts.checks.check_spec_deltas`
- `openspec validate --changes`
