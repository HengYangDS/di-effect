# Tasks: Harden Hosted Portability CI

---

## Status

- State: archived
- Progress: 30/30 completed
- Last Updated: 2026-05-13

---

## Change Preparation

- [x] 0.1 Capture hosted GitLab failure evidence for dev/master pipelines and classify errors and
  warnings.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Record design decisions for proof-lane and runtime-readiness boundaries.

---

## Implementation

- [x] 1.1 Harden runtime-floor compatibility runtime startup for `attrs` dataclass transforms and
  map backend runtime bases.
- [x] 1.2 Make dev requirements and dev-toolchain readiness interpreter-aware for legacy portability
  lanes.
- [x] 1.3 Make markdown command planning independent of unavailable Node/npx while preserving
  execution-time failure in docs lanes.
- [x] 1.4 Harden Typer context signatures for generated command signatures.
- [x] 1.5 Exclude runtime residue from source-boundary scans that run under pytest-xdist.
- [x] 1.6 Update CI drift skill guidance with the new warning classifications and proof order.
- [x] 1.7 Harden GitLab pip bootstrap so legacy pip root-user warnings are handled without hiding
  real stderr or exit codes.
- [x] 1.8 Harden post-rewrite branch cleanup so Git worktree `+` status markers cannot become
  deletion candidates.
- [x] 1.9 Harden DocOS registry materialization so wall-clock-only date changes do not create hosted
  policy drift.
- [x] 1.10 Seed GitLab pip/uv cache directories so empty cache uploads do not emit repo-owned
  warning noise.
- [x] 1.11 Prebind lazy TOML-backed policy module attributes through the shared policy helper.
- [x] 1.12 Harden optional-service import tests to patch repo-owned lazy import boundaries instead
  of incidental module-level imports.
- [x] 1.13 Split hosted test-stage concerns so full tests keep coverage artifacts without fail-under
  enforcement, and optional pydantic locks run inside isolated smoke venvs with `pip check` and
  runtime-version proof.
- [x] 1.14 Align the dataeng/soda optional-dependency Python boundary across package metadata,
  generated manifests, lockfiles, and hosted smoke proof so Python 3.12 does not fall back to a
  `dask-sql` native source build.
- [x] 1.15 Make optional pydantic smoke warning handling fail closed while narrowly allowlisting the
  classified third-party governance-profile warnings.

---

## Validation

- [x] 2.1 Run focused unit tests for compatibility runtime, dev-toolchain, docs planning, Typer
  signatures, act workflow tests, and source-boundary scans.
- [x] 2.2 Run ruff format/check on changed Python and test files.
- [x] 2.3 Run GitLab local proof for the affected hosted portability/fast paths and scan warnings.
- [x] 2.4 Run GitHub act local proof and classify warnings.
- [x] 2.5 Validate OpenSpec changes/specs and archive layout before local closeout.
- [x] 2.6 Add branch cleanup regression coverage for linked-worktree marker parsing.
- [x] 2.7 Add DocOS registry regression coverage for cross-day deterministic checks.
- [x] 2.8 Document GitLab cache warning classification and harden bootstrap cache path setup.
- [x] 2.9 Keep DocOS registry clock-stability coverage independent of host-only markdown formatter
  runtime in legacy portability lanes.
- [x] 2.10 Add hosted test-stage drift guidance covering coverage fail-under and optional dependency
  isolation.
- [x] 2.11 Run hosted-template local GitLab proof for `tests`, `tests-versioned-pydantic`, and
  `tests-versioned-pydantic` before closeout.
- [x] 2.12 Close out locally to `dev`, `master`, and `integration/dev`, push only `dev` and
  `master`, and monitor remote CI to terminal state.
