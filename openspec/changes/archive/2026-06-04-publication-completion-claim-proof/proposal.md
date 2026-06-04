# Proposal: publication-completion-claim-proof

---

## Why

`publication_complete` is now visible as a stronger completion claim, but it remains permanently
false. That is safe but incomplete: the repository already has local remote-tracking ref policy and
retained remote CI evidence parsing, so a stronger publication claim can be proven without adding a
new harness authority or calling a remote provider.

---

## What Changes

In scope:

- Let `publication_complete` become ready when local closeout is ready, the task branch is contained
  in current public refs, and retained remote CI evidence proves success for those public refs.
- Keep the claim fail-closed when root, task branch, public refs, workspace cleanliness, or retained
  CI success evidence is missing.
- Add focused unit coverage for proven publication and unpublished task branch gaps.

Out of scope:

- Fetching remote refs.
- Calling GitLab, GitHub, or any hosted CI provider API.
- Treating `submit/*` review publication as final public publication.
- Making publication completion a blocking closeout gate.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=publication-completion-claim-proof; reuse=extend;
  change=publication completion claims can be satisfied by existing local remote-tracking refs and
  retained remote CI success evidence while remaining fail-closed when that proof is absent;
  facet:lifecycle=runtime; facet:surface=cli; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/completion_claims.py
    ```

  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/convergence.py`
  - `packages/di-effect-cli/src/di_effect_cli/control_plane/commands/tasking/status.py`
  - `tests/unit/di_effect_cli/test_control_plane_task_convergence.py`

- Interfaces, migrations, or operational risks:

  - `publication_complete` remains false for dirty, unpublished, or unproven local work.
  - The proof uses only local git refs and retained evidence files.
