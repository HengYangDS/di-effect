# Design: Harden compat capability authority

---

## Context

The repository already distinguishes three compatibility ownership patterns in practice:

- `di_effect_foundation.*` modules own explicit compat wrappers
- stdlib-name backports such as `contextvars` and `graphlib` rely on the stdlib import path
- a small number of local shims such as `di_effect_core.concurrency.asyncio.to_thread` remain
  intentionally local

Before this change, those categories were only documented indirectly in ADR prose. There was no
tracked registry that told proof tooling which capability owned which symbol, and there was no
repo-local gate that rejected new shared wrappers when a canonical owner already existed.

That gap allowed a redundant passthrough wrapper to appear in
`di_effect_core.injector.services.asyncio.resolver`, and it also let one local alias hop hide the
same problem in `to_pmap -> pmap -> di_effect_foundation.runtime.map_backend.map_backend`. The
repository had no local-first proof that would fail either pattern before review or follow-up
cleanup.

---

## Goals / Non-Goals

**Goals:**

- make canonical compatibility ownership explicit and machine-readable
- keep the authority model small enough to review and extend safely
- fail exact redundant shared passthrough wrappers locally in proof lanes
- preserve explicit exceptions for stdlib-same-name modules and approved local shims

**Non-Goals:**

- infer arbitrary semantic equivalence between unrelated helpers
- auto-rewrite every compatibility call site in the repository
- replace existing compat-import governance or public API governance checks

---

## Decisions

- Decision: store compatibility authority in one tracked TOML policy. Rationale: the canonical owner
  set must be reviewable, diffable, and available to both proof tooling and human governance
  surfaces.
- Decision: keep authority kinds limited to `compat`, `stdlib_same_name`, and `local_shim`.
  Rationale: these are the three ownership modes already established by ADR-008 and ADR-032; adding
  more kinds without concrete need would weaken review clarity.
- Decision: detect only exact passthrough wrappers. Rationale: the proof gate should fail obvious
  duplicate shared wrappers without inventing a broad semantic analyzer that risks false positives
  on helpers that normalize inputs or add behavior.
- Decision: resolve same-module wrapper chains before classifying a redundant wrapper. Rationale: a
  second wrapper can hide behind one local alias hop (for example `to_pmap -> pmap ->` canonical
  compat target); the checker should still attribute that chain to the same canonical owner.
- Decision: fail stale allowlist entries while keeping bounded explicit historical aliases
  allowlisted. Rationale: wrapper exceptions are temporary governance residue, but a small number of
  historical aliases may remain intentionally while governed consumers migrate to the canonical
  owner.
- Decision: move the touched `async_resolver` call site to the canonical local shim and move the
  touched `to_pmap` consumers to `pmap` instead of preserving the wrappers. Rationale: the runtime
  surfaces already have the correct owner modules, so the safest fix is to call them directly and
  let the new gate prevent regression.

---

## Validation

- `di-effect test run --pytest-args
  "tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py
  tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py
  tests/unit/di_effect_cli/test_run_policy.py tests/unit/di_effect_tooling/repo/config/
  tests/unit/di_effect_tooling/repo/policy/catalog/step_builder/test_python.py --no-cov"`
- `di-effect test run --pytest-args "tests/unit/di_effect_core/test_pmap.py
  tests/unit/di_effect_core/test_scope_builder.py tests/unit/di_effect_core/test_events.py
  tests/unit/di_effect_events/test_event_adapters.py
  tests/unit/di_effect_stream/test_stream_scopes.py tests/unit/di_effect_web/test_web_scopes.py
  tests/unit/di_effect_data/test_pipeline.py --no-cov"`
- `di-effect repo check compat capability-authority`
- `openspec validate --changes`
- `openspec validate --specs`
- `di-effect policy run --mode fast --changed-only` (fails only on pre-existing
  `check_execution_surface_private_access` debt already reproducible on `dev`)
