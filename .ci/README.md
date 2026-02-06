# CI/CD Templates

This directory contains platform-agnostic CI templates. Copy and customize the
file that matches your hosting platform.

## Templates

- github-actions.yml.template
- gitlab-ci.yml.template
- makefile-ci.sh.template
- renovate.json.template

## Core Commands

These templates rely on repo tooling:

- python scripts/run/run_policy.py
- python scripts/run/run_tests.py
- python scripts/benchmarks/run_benchmarks.py
- python scripts/run/run_matrix_tests.py

## Notes

- Default branch is master.
- Install requirements from requirements-dev.txt (and optionally
  requirements-optional.txt).
- Adjust Python version matrix to your support policy.
- Benchmarks run via `scripts/benchmarks/run_benchmarks.py` (GitHub: skip on PRs, GitLab: manual).
- `makefile-ci.sh.template` runs benchmarks only when `DI_EFFECT_RUN_BENCHMARKS=1`.
