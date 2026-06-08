# Tasks

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-06-06

---

## 1. Implementation

- [x] 1.1 Add Ruff wrapper passthrough support for output format, output file, no-cache,
  force-exclude, check-mode rule selectors, exit-zero, fix, and unsafe-fixes.
- [x] 1.2 Auto-select GitHub/GitLab Ruff diagnostic formats in hosted CI check mode.
- [x] 1.3 Resolve Ruff diagnostic output files under the repository root and prepare parent artifact
  directories.

## 2. Verification

- [x] 2.1 Add unit coverage for explicit and CI-derived Ruff output formats, output files,
  check-mode-only rule controls, and check-mode-only fix controls.
- [x] 2.2 Run focused Ruff, tests, OpenSpec, and policy checks.
