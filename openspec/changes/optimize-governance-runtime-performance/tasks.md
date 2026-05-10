# Tasks: optimize-governance-runtime-performance

---

## Status

- State: validated
- Progress: 23/24 completed
- Last Updated: 2026-05-10

---

## Change Preparation

- [x] 0.1 Confirm the batch is scoped to kernel-convergence governance runtime performance and
  validation hardening.
- [x] 0.2 Route proof-lane runtime optimization to `proof-lane-execution`.
- [x] 0.3 Route hook/IDE runtime hardening to `control-plane-coordination`.
- [x] 0.4 Route retained pytest report count correction to `output-governance`.

---

## Implementation

- [x] 1.1 Cache mdformat runtime handles and TOML option reads per process.
- [x] 1.2 Add dynamic process chunking for strict mdformat multi-file runs.
- [x] 1.3 Add dynamic process chunking for full module-layout file-local checks.
- [x] 1.4 Add conservative content prefilters for command-literal scans.
- [x] 1.5 Add a cheap no-`from` prefilter for import-style scans.
- [x] 1.6 Remove the public hook-loading facade and inline minimal hook entrypoint bootstrap.
- [x] 1.7 Refresh Git index metadata after IDE settings sync writes.
- [x] 1.8 Make retained pytest reports use terminal reporter stats for public counts.
- [x] 1.9 Add focused tests for IDE sync Git-index refresh and pytest report counts.
- [x] 1.10 Add dynamic process chunking for import-style full scans while keeping small scopes
  serial.
- [x] 1.11 Narrow text-boundary JSON-write and retired-module source filters.
- [x] 1.12 Tune CLI smoke large-scope default jobs dynamically for subprocess-startup-bound proof
  lanes.

---

## Validation

- [x] 2.1 Run focused ruff format/check on touched Python and hook files.
- [x] 2.2 Run focused pytest for mdformat, strict audits, command literals, import style, module
  layout, IDE sync, and pytest reporting.
- [x] 2.3 Run focused text-boundary, command-literals, import-style, execution-boundary, githook,
  and var-layout checks.
- [x] 2.4 Run OpenSpec change-completeness and official validation.
- [x] 2.5 Run `kernel-convergence-quick`.
- [x] 2.6 Run full cached and uncached kernel-convergence closure profiles, then inspect timing
  reports for remaining hotspots.
- [x] 2.7 Run focused CLI smoke unit tests and no-cache smoke execution with the dynamic large-scope
  worker default.

---

## Closeout

- [ ] 3.1 Archive the OpenSpec change after the task branch is integrated.
