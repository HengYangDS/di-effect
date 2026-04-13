# Proposal: Accelerate Pre-Commit Fast Lane

______________________________________________________________________

## Why

Recent repository work exposed a recurring developer-experience failure mode: local
`pre-commit` protection is correct in principle, but the default commit path spends most
of its wall time inside Docker-backed `pre-commit` orchestration rather than inside the
actual repo checks. On Windows hosts this becomes acute when a single hook autofix causes
the entire staged set to rerun. Follow-up measurements on the same host showed that the
slow path is dominated by repository-wide git diff probes and Python cold-start/import
cost on the Docker bind-mounted worktree, not by the fast-lane checks themselves.

The repository needs a faster local commit path that preserves the canonical full
governance surface for heavy enforcement while removing avoidable duplicate work from the
default fast lane.

______________________________________________________________________

## What Changes

In scope:

- Narrow `.githooks/pre-commit` autofix retries to the auto-fixed files when the initial
  failure is autofix-only.
- Default `.githooks/pre-commit` to a curated fast-lane config and a host-preferred
  execution path when the local toolchain is available, while preserving the canonical full
  config and Docker fallback when heavy enforcement is requested.
- Add a scoped fast-lane runner that reuses `pre-commit` hook environments but replaces
  repository-wide diff probes with manifest-scoped file snapshots, and ensure the Docker
  fallback uses the tracked fast config instead of forcing the canonical full config.
- Remove unnecessary always-run dispatch for `check-execution-boundary` so unrelated
  commits do not pay that cost.

Out of scope:

- Replacing every Docker-backed hook or policy lane with host-mode execution.
- Reworking the canonical full `.pre-commit-config.yaml` into a different policy surface.
- Lowering CI, policy, or heavy local proof requirements.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=reduce default local pre-commit latency without relaxing
  heavy proof enforcement; facet:lane=pre-commit,performance=fast-path

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.githooks/pre-commit`
  - `.pre-commit-config.yaml`
  - `.pre-commit-fast.yaml`
  - `scripts/run/run_scoped_pre_commit.py`
  - `tests/unit/scripts/test_pre_commit_hook.py`
  - `tests/unit/scripts/test_run_scoped_pre_commit.py`

- Interfaces, migrations, or operational risks:

  - Local contributors keep the same canonical full pre-commit config, but the default hook
    now selects a curated fast-lane subset and prefers host execution unless heavy
    enforcement or an explicit Docker override is requested.
  - The fast-lane subset introduces a mirrored config surface, so targeted tests and check
    output must guard against drift in the runtime selection logic.
  - The scoped runner is intentionally limited to `.pre-commit-fast.yaml`; the canonical full
    config remains on stock `pre-commit` orchestration semantics.
