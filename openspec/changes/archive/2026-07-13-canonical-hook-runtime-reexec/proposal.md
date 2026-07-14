# Proposal: Canonical Hook Runtime Re-exec

---

## Why

The global Homebrew Python 3.14 baseline can satisfy the repository's Python 3.12 floor while
lacking the dependencies required by Git-hook modules. A floor-only guard therefore lets a supported
but noncanonical interpreter reach repository imports and fail before the existing host environment
can protect the hook.

The hook bootstrap already discovers the active or primary-worktree canonical interpreter. It must
use that discovery whenever the canonical executable differs from the outer interpreter, not only
when the outer interpreter is below the floor.

---

## What Changes

In scope:

- Re-exec a tracked Git hook under an available canonical project interpreter whenever it differs
  from the current executable, including when the current executable already satisfies the version
  floor.
- Preserve the existing actionable failure when an unsupported outer interpreter has no canonical
  fallback.
- Add focused regression proof and record the bounded hook-runtime decision in the harness map.

Out of scope:

- Changing the Python 3.12 runtime floor or the global Homebrew Python 3.14 baseline.
- Adding a second hook bootstrap, new runtime manager, or compatibility wrapper.
- Changing Git hook behavior unrelated to interpreter selection.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=git-hook-canonical-runtime-resolution; reuse=extend; change=hook
  bootstrap re-execs supported noncanonical interpreters into the canonical project runtime before
  repository imports; facet:lifecycle=runtime; facet:surface=schema; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.githooks/_hook/repo/interpreter.py`
  - `tests/unit/githooks/test_hook_interpreter.py`
  - `docs/_meta/agent_harness_surface_map.json`

- Interfaces, migrations, or operational risks:

  - Existing hook entrypoints retain their interface; only the selected interpreter changes when a
    canonical project runtime is discoverable.
  - Rollback is one reversible code change; no runtime installation, process action, or data
    migration is involved.
