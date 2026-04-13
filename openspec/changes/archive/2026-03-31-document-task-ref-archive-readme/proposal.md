# Proposal: Document task-ref archive helper inventory

______________________________________________________________________

## Why

`python -m scripts.git.archive_task_branch_refs` is now the canonical local-first closeout command
for archiving finished task refs before optional deletion. The runbook registry, IDE tooling guide,
and contributing guide already point operators at that flow, but [`scripts/README.md`](../../../../scripts/README.md)
still omits the command from the Git helper inventory.

That leaves one canonical discovery surface inconsistent with the live workflow. Operators who start
from the helper inventory can still miss the supported branch-ref cleanup path and fall back to ad
hoc local deletion.

______________________________________________________________________

## What Changes

In scope:

- add `archive_task_branch_refs` to the Git helper section in [`scripts/README.md`](../../../../scripts/README.md)
- route the helper-inventory discoverability update through the existing `document-lifecycle`
  capability instead of treating it as an untracked docs-only exception

Out of scope:

- changing task-ref archive/delete runtime behavior, preservation roots, or cleanup defaults
- broad reordering, regeneration, or automation changes for the wider script inventory

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=canonical helper inventory docs MUST expose repo-standard local-first git cleanup surfaces once those surfaces become the endorsed worktree closeout path; facet:lifecycle=authoring; facet:surface=docs,cli; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`scripts/README.md`](../../../../scripts/README.md)
  - [`openspec/changes/document-task-ref-archive-readme/`](./)

- Interfaces, migrations, or operational risks:

  - docs-only discoverability sync; no runtime behavior or migration impact
