# Proposal: hook-runtime-test-env-isolation-20260606

---

## Why

The standard branch pre-push gate correctly runs changed tests from inside a Git hook runtime. The
hook interpreter guard sets `DI_EFFECT_HOOK_RUNTIME_REEXEC=1` after re-execing into the canonical
Python 3.12 runtime, and that marker was still inherited by delegated changed-test pytest
subprocesses. A githook runtime test then simulated an unsupported outer interpreter but skipped the
simulated re-exec path because the inherited marker was already set.

## What Changes

In scope:

- Treat `DI_EFFECT_HOOK_RUNTIME_REEXEC` as hook-control env for changed-test subprocess isolation.
- Add a focused changed-test runtime regression proving the marker is scrubbed before pytest runs.
- Clarify the proof-lane execution requirement so the hook reexec marker is named explicitly.

Out of scope:

- Changing Git hook runtime resolution behavior.
- Changing branch publication policy or hosted CI runtime lanes.
- Adding a new hook command surface.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=changed-test-hook-runtime-env-isolation; reuse=extend;
  change=changed-test subprocesses scrub the hook runtime reexec marker before delegated pytest
  execution; facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local

## Impact

- Affected code/tests:

  - Paths:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/tests/changed/runtime.py
    tests/unit/di_effect_tooling/tests/changed/test_runtime.py
    ```

- Affected spec:

  - Path:

    ```text
    openspec/specs/proof-lane-execution/spec.md
    ```
