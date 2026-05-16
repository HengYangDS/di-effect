# Proposal: enforce-archived-task-state

---

## Why

Archived OpenSpec changes are canonical historical evidence, but archive layout validation only
checked path shape and required files. Some archived `tasks.md` files still declared active or
in-progress state, missed status blocks, or carried downstream follow-up items as unchecked archive
tasks. That makes closeout evidence ambiguous for humans and agents.

---

## What Changes

In scope:

- Make `di-effect repo openspec archive-layout --check` validate archived task state and progress.
- Normalize existing archived `tasks.md` files to `State: archived` with complete checklist
  progress.
- Convert future or deferred downstream items in archived task files into non-checklist follow-up
  ledger notes instead of incomplete implementation tasks.

Out of scope:

- Reopening historical OpenSpec changes.
- Changing official OpenSpec archive semantics.
- Executing deferred post-LTS or MCP-owner-selected follow-up work.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `change-lifecycle`: subject=archived-task-state-validation; reuse=extend;
  change=Repo-local archive-layout validation enforces archived task state, complete progress, and
  synchronized checklist counts for already archived OpenSpec changes; facet:lifecycle=archive;
  facet:surface=cli

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.openspec_spec.cli.archive.layout`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/archive/test_layout.py`
  - archived `openspec/changes/archive/*/tasks.md`

- Interfaces, migrations, or operational risks:

  - `archive-layout --check` becomes stricter and now catches stale archived task evidence.
  - Historical follow-up notes remain visible, but no longer count as unfinished archived tasks.
