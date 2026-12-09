# Proposal

## Why

Both CI pipelines run the repository's declared environment setup, `mise run bootstrap`, as their
first step. The full proof does not: it syncs the environment and runs the tests through its own
gates. Change `python-range-314` therefore passed two full proofs while its `bootstrap` task no
longer rendered, and the first pipeline after its publication failed in that step.

## What Changes

- The proof gains a gate that runs the declared environment setup task and is judged by its exit
  code, so a task that does not render or does not complete fails the proof.
- The capability states that the proof checks what the pipelines run before it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-checks`: a requirement that the proof runs the repository's declared environment
  setup.

## Impact

- `.ethos/profile.toml`: one gate. The proof gains one step that takes seconds once the environment
  is synced.
- No package, dependency or API changes.
- Out of scope: the CI pipelines, which already run the task; and each gate's own environment sync.
