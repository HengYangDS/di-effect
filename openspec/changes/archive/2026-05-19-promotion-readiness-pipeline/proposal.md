# Proposal: promotion-readiness-pipeline

---

## Why

Strict push has been the first place where some closeout drift becomes fully visible. The repeated
pattern is not a code bug in one generated file; it is an execution-order problem: task-local proof,
OpenSpec archive, closeout replay, generated artifact sync, host environment preparation, and
changed-test proof are not projected as one pre-publication readiness state.

This change makes that state explicit and fail-closed so agents can find blockers before push.

## What Changes

In scope:

- Add a read-only promotion-readiness command that reports whether strict publication can proceed.
- Include generated-artifact graph entries for common strict-push drift surfaces.
- Include host-env readiness so repeated local environment preparation is treated as a blocker, not
  as invisible background work.
- Serialize `di-effect` host-env bootstrap writes so parallel command probes cannot corrupt a
  worktree-local pixi environment.
- Surface promotion-readiness refs in the global execution capsule.

Out of scope:

- Publishing task or integration branches.
- Mutating generated artifacts from the readiness command.
- Replacing strict push, OpenSpec archive, or task closeout.
- Changing the current runtime line support boundary.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=strict-promotion-readiness; reuse=extend; change=Strict
  publication readiness is projected before push with host-env, coordination, OpenSpec, artifact,
  and changed-test gates; facet:lifecycle=validation; facet:surface=cli,schema
- `agent-surface-contracts`: subject=promotion-readiness-capsule-ref; reuse=extend; change=The
  execution capsule carries bounded promotion-readiness status and deep-context commands;
  facet:lifecycle=runtime; facet:surface=schema

## Impact

- Affected code/tests:

  - `di-effect`
  - `di_effect_tooling.repo.autonomy.promotion_readiness`
  - `di_effect_tooling.repo.autonomy.execution_capsule`
  - command-plane autonomy registration
  - focused autonomy and CLI command tests

- Interfaces, migrations, or operational risks:

  - The command is additive and read-only.
  - The root `di-effect` wrapper gains a local bootstrap lock around pixi/pip host-env writes.
  - Existing execution-capsule JSON gains an additive `promotion_readiness` field.
