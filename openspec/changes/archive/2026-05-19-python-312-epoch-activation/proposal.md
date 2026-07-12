# Change: python-312-epoch-activation

---

## Why

The current capsule says the current-LTS extraction queue is closed and all remaining extraction
corpus material is deferred post-LTS evidence. Keeping Python 3.12 as only a deferred idea now
wastes iteration time: agents repeatedly re-explain the same boundary instead of reading one
activation record with blocker gates, package floor evidence, compat-retirement facts, and
extraction corpus extraction corpus refs.

This change makes Python 3.12 epoch activation a concrete governed transition surface without
silently changing the active runtime floor package support line in the same slice.

## What Changes

- Add a read-only Python 3.12 epoch readiness owner under governance, not under `di-effect-tooling`.
- Add a public command-plane surface: `di-effect repo epoch python312-readiness`.
- Add execution-capsule projection for the Python 3.12 epoch so the next action can move from
  "terminal current-LTS posture" to an executable epoch transition.
- Bind extraction corpus queued packs into the epoch payload as extraction corpus evidence only.
- Preserve runtime floor current-LTS behavior until a governed destructive epoch switch retires
  package floors and the approved compatibility boundary.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=python312-epoch-readiness; reuse=extend; change=runtime readiness
  must expose Python 3.12 epoch gates, package floor blockers, and runtime-floor
  compatibility-retirement blockers before destructive epoch migration;
  facet:lifecycle=validation,runtime
- `agent-surface-contracts`: subject=python312-capsule-next-action; reuse=extend; change=execution
  capsules must expose Python 3.12 epoch readiness when current-LTS extraction corpus entries are
  closed and only deferred post-LTS packs remain; facet:lifecycle=runtime,validation
- `data-platform`: subject=post-lts-extraction corpus-epoch-evidence; reuse=extend; change=deferred
  extraction corpus packs remain evidence for P312/data-platform activation without becoming
  current-LTS provider execution support; facet:lifecycle=authoring,validation

## Impact

- Affected code/tests:

  - `packages/di-effect-governance/src/di_effect_governance/epoch/python312.py`
  - `packages/di-effect-governance/src/di_effect_governance/epoch/python312_cli.py`
  - CLI registry extension:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/python_epoch.json
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `tests/unit/di_effect_governance/test_python312_epoch.py`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`

- Interfaces, migrations, or operational risks:

  - New additive command and additive capsule payload field: `python312_epoch`.
  - Capsule next action changes when extraction corpus is terminal-current-LTS and only deferred
    post-LTS entries remain.
  - This change does not raise package `requires-python` floors yet.

## Non-Goals

- Removing `packages/removed runtime package`.
- Raising all package floors to Python 3.12 in this slice.
- Making Rust a required runtime substrate.
- Executing provider backends, target data engines, or rollback adapters.
- Copying files from the archived extraction evidence worktree.
