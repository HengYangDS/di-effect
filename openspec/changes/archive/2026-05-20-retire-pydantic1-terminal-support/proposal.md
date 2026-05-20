# Proposal: Retire Pydantic 1 Terminal Support

---

## Why

The repository has crossed into the Python 3.12 epoch, but Pydantic 1 still exists as a live
optional dependency, CI proof lane, stdlib runtime adapter, and generated requirements surface. That
keeps a retired Python 3.6 compatibility decision active inside the terminal runtime shape and
forces strict-push/proof cycles to keep proving an obsolete branch.

This change removes the Pydantic 1 authority surface and absorbs the retained design-prep facts as
historical evidence. Current terminal behavior should be simpler: Python 3.12+ plus Pydantic 2
runtime validation and optional proof lanes only.

---

## What Changes

In scope:

- Remove the `optional-pydantic1` requirements group, lockfile, install target, CI jobs, and smoke
  script acceptance path.
- Collapse stdlib Pydantic loader/validation APIs to one unversioned Pydantic 2 terminal contract.
- Update optional requirement generation and installation metadata so generated proof lanes are
  `optional-pydantic{,-profile}` rather than pydantic1/pydantic2 split lanes.
- Add design-prep resolution evidence that branch-local Pydantic 1/Python 3.6 facts are superseded
  by the Python 3.12 terminal epoch.
- Regenerate affected requirement, CI, runbook, catalog, and quality inventory artifacts.

Out of scope:

- Reintroducing deprecated wrapper names or aliases from removed Pydantic 1 helpers.
- Target backend execution, Rust runtime implementation, or package topology moves unrelated to the
  Pydantic 1 terminal cleanup.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=pydantic-terminal-runtime; reuse=extend; change=Python 3.12 epoch
  runtime readiness must treat Pydantic 2 as the only supported pydantic runtime validation surface;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema
- `proof-lane-execution`: subject=pydantic-terminal-proof-lanes; reuse=extend; change=hosted and
  local optional pydantic proof lanes must generate and execute only Pydantic 2 lock/proof surfaces;
  facet:lifecycle=validation,runtime; facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `.config/requirements/requirements-optional-pydantic*.txt`
  - `.config/requirements/requirements-optional-pydantic*.lock`
  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.yml.template`
  - `.config/ci/run_optional_pydantic_smoke.sh`
  - `justfile`
  - `packages/di-effect-core/src/di_effect_core/optional/frameworks/pydantic.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/interop/validation.py`
  - `packages/di-effect-stdlib/src/di_effect_stdlib/registry.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/runtime/installation.py`
  - focused tests under `tests/unit/di_effect_core`, `tests/unit/di_effect_stdlib`, and
    `tests/unit/di_effect_tooling/repo`
  - `openspec/specs/runtime-readiness/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - Versioned and runtime-present transition helpers are intentionally not forwarded.
  - Consumers must call `load_pydantic_model` or `validate_pydantic` with models exposing
    `model_validate`.
