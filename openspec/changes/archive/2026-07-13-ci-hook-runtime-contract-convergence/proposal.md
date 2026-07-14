# Proposal: CI Hook Runtime Contract Convergence

---

## Why

The accepted offline pre-commit cache admission is implemented in the CI pipeline, but its direct
dependency on the canonical pre-commit owner is absent from the module contract. Its Node 26
runtime-policy test also bypasses the repository JSON test boundary. Both defects make the accepted
proof lane fail its own policy gates even though the behavior already has one owner.

The tracked hook bootstrap has a second, independent admission defect: it treats a Python version
floor as sufficient before repository imports. On this host, Homebrew Python 3.14 meets the floor
but cannot import `attrs`; a normal hook must therefore select an import-ready project host env
before any arbitrary `DI_EFFECT_PYTHON` override. A bounded child may use an external interpreter
only through its existing explicit authorization flag.

---

## What Changes

In scope:

- Declare the existing CI pipeline dependency on the canonical pre-commit owner and use the
  repository JSON test loader in the Node 26 policy proof.
- Make Git-hook interpreter selection prefer an import-ready active or primary project host env.
- Permit an explicit external `DI_EFFECT_PYTHON` override only when
  `DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1` is present for a bounded child.
- Record and prove the behavior through the existing `proof-lane-execution` capability.

Out of scope:

- Changing offline cache admission states, cache contents, hook APIs, Python runtime floor, or
  matrix membership.
- Installing dependencies from hooks, vendoring pre-commit environments, or changing global Homebrew
  Python routing.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=git-hook-canonical-runtime-admission; reuse=extend; change=normal
  hooks prefer an import-ready canonical project host env and admit an external interpreter only for
  an explicitly bounded child; facet:lifecycle=runtime; facet:surface=cli;
  facet:authority=repo-local; facet:execution=host; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_runtime_policy.py`
  - `.githooks/_hook/repo/interpreter.py`
  - `tests/unit/githooks/test_hook_interpreter.py`

- Interfaces, migrations, or operational risks:

  - The CI command and Git hook entrypoints retain their public interfaces.
  - The normal hook path becomes more deterministic: a host-level override cannot bypass an
    available import-ready project interpreter.
  - Rollback is limited to this task branch; no download, daemon, process, or external operation is
    introduced.
