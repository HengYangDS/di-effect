# Proposal: mechanize-lifecycle-storage-health

---

## Why

Long-running agentic batches accumulate local evidence bundles, runtime caches, and residual
workspace directories. When these surfaces are not projected as bounded lifecycle facts, agents and
humans confuse active work with retained evidence or disposable cache. That increases token load,
slows execution, and can make closeout look blocked after the real task work is already complete.

---

## What Changes

In scope:

- Add a local task-branch preservation GC command that reports duplicate preservation bundles and
  can apply safe duplicate removal.
- Add storage/corpus health to autonomy coordination status so long-running agents see retained
  extraction corpus, preservation size, cache size, and non-registered project-directory residue
  separately.
- Add tests that prove preservation GC keeps the newest duplicate task/head evidence and leaves
  unique evidence intact.

Out of scope:

- Publishing or deleting remote branches.
- Removing the retained `task/target-design-extraction corpus` worktree.
- Deleting unique historical preservation evidence by age alone.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=lifecycle-storage-health; reuse=extend; change=Agentic
  coordination status reports storage/corpus health and task-branch preservation GC exposes safe
  duplicate cleanup for local evidence bundles; facet:lifecycle=runtime,archive;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.task_branch.preservation`
  - `di_effect_tooling.repo.task_branch.cli.preservation_gc`
  - `di_effect_tooling.repo.autonomy.coordination_status`
  - command-plane registry extension for branch workflows
  - focused unit tests for preservation GC and coordination status

- Interfaces, migrations, or operational risks:

  - New command is dry-run by default and only mutates off-repo preservation bundles with `--apply`.
  - Coordination status remains read-only.
