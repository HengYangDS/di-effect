# Proposal: Normalize Archived OpenSpec Task State

---

## Why

The official OpenSpec archive flow can move an active change into `openspec/changes/archive/` while
leaving its `tasks.md` status line as `State: active`. Repo-local archive layout then rejects the
result because archived change records must declare `State: archived`.

That failure is a mechanism gap, not contributor intent: the repository asks contributors to use the
official archive command, but still requires manual repair immediately after that command succeeds.

---

## What Changes

In scope:

- Keep official `openspec archive` as the lifecycle authority.
- Capture the archive directory set before invoking the official CLI.
- After a successful archive, normalize only the existing `State:` line in `tasks.md` files inside
  newly created archive directories.
- Preserve the current Markdown normalization and live-spec guard ordering.
- Add focused unit coverage for new archive state normalization and historical archive non-rewrite.

Out of scope:

- Changing official OpenSpec lifecycle semantics.
- Synthesizing missing `tasks.md` status metadata, progress lines, or checklist items.
- Normalizing historical archive folders.
- Changing archive-layout validation policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=official-archive-closeout; reuse=reuse; change=repo-local official
  archive wrapper normalizes newly generated archive task state before post-archive guards while
  leaving official archive semantics primary; facet:lifecycle=archive; facet:execution=host

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/official.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/model/tasks_status.py`
  - `tests/unit/di_effect_tooling/openspec/cli/test_official.py`
  - `tests/unit/di_effect_tooling/repo/openspec_change/model/test_tasks_status.py`
  - `openspec/specs/change-lifecycle/spec.md`

- Interfaces, migrations, or operational risks:

  - Successful archive invocations may now rewrite `tasks.md` under the new archive directory before
    live-spec guard output.
  - Existing archives are intentionally untouched.
  - Missing status/progress/checklist defects remain visible to archive-layout validation.
