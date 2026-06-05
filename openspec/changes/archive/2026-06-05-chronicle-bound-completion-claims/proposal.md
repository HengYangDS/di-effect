# Proposal: chronicle-bound-completion-claims

---

## Why

As of 2026-06-05, completion claims distinguish local task completion from publication completion,
but the projection is still grounded in closeout plans, Git public refs, and retained CI rows. That
is a useful read model, but it is not yet bound to Chronicle evidence. For long-running agent work,
this leaves a gap: an agent can report a completion claim without showing that the judged execution
stream contains matching task evidence.

The agent harness surface map identified this as the next hardening step. The fix should not create
a new lifecycle authority or write Chronicle rows. It should make the existing typed completion
claims stricter and more transparent by reading existing Chronicle evidence and surfacing missing
Chronicle evidence as an explicit blocking gap.

---

## What Changes

In scope:

- Extend typed completion claims with read-only Chronicle evidence binding.
- Load existing `var/system/chronicle.jsonl` through the shared Chronicle loader when a repository
  root is available.
- Add bounded `chronicle_refs` and `evidence_refs` fields to completion claim payloads.
- Require matching Chronicle evidence before `local_task_complete` or `publication_complete` can be
  ready.
- Keep status, convergence, and awareness surfaces on the same shared completion-claim projection.
- Add focused tests for ready claims with Chronicle evidence and blocked claims without it.

Out of scope:

- Writing new Chronicle events.
- Changing task closeout mutation semantics.
- Changing remote publication or CI evidence capture.
- Creating a new harness authority, runtime, or provider integration.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=chronicle-bound-completion-claims; reuse=extend;
  change=typed completion claims become read-only projections over closeout, public refs, retained
  CI evidence, and matching Chronicle task evidence; facet:surface=cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/completion_claims.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_cli/test_control_plane_task_convergence.py
    ```

  - Path:

    ```text
    openspec/specs/control-plane-coordination/spec.md
    ```

  - Path:

    ```text
    docs/_meta/agent_harness_surface_map.json
    ```

  - Path:

    ```text
    docs/studies/dossiers/agent-harness-surface-map.md
    ```

- Interfaces, migrations, or operational risks:

  - Adds fields to existing completion-claim payloads; it does not remove existing fields.
  - Existing clean checkouts without Chronicle rows will report explicit `chronicle_evidence`
    blocking gaps instead of silently treating closeout-only data as fully ready.
  - The change remains read-only and must not mutate `var/system/chronicle.jsonl`.
