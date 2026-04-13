# Proposal: Harden proof lane runtime

______________________________________________________________________

## Why

Interactive proof surfaces regressed on three fronts at the same time:

- `pre-commit` buffered output and could appear hung for minutes while expensive hooks ran.
- `pre-push` lost diff-aware scope on new-branch pushes and could fall back to conservative
  template validation even when the actual push delta was narrow.
- `run_policy --mode full` still treated some performance features as fast-lane-only even when the
  underlying steps were read-only and cache-safe.

Those failures were not just about raw duration. They broke the operator contract that proof lanes
must stay observable, scope-aware, and deterministic while preserving Docker-first execution.

There was also a fourth runtime gap inside `run_policy --changed-only`: the top-level policy run
could resolve a narrow diff scope, but nested checks such as `check_config_layout.py` still had to
recompute scope independently unless the caller had already injected a manifest. That left a large
long-tail hotspot in direct `run_policy` invocations and risked inheriting stale manifest scope in
full-mode runs.

______________________________________________________________________

## What Changes

In scope:

- Make hook and policy runtime commands stream output or heartbeats instead of failing silently
  during long-running proof steps.
- Keep pre-push diff derivation precise for new-branch pushes by resolving a remote-default
  merge-base before widening scope.
- Allow full policy mode to reuse bounded read-only parallelism and safe cache-backed overrides
  without changing the normative proof scope.
- Materialize the resolved `run_policy --changed-only` diff scope into a manifest for nested checks,
  and clear inherited manifest scope when policy runs require repo-wide validation.
- Document the new heartbeat, timeout, and fast-lane runtime semantics for operators.

Out of scope:

- Replacing Docker-backed proof lanes with host-first execution.
- Loosening proof coverage or removing existing quality gates from full validation.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hook and policy runtimes stay observable, derive precise diff scope
  for new-branch pushes, and reuse safe read-only acceleration features in full validation without
  changing normative proof coverage; facet:lifecycle=validation; facet:surface=git-hooks,cli,docs;
  facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [.githooks/pre-commit](../../../../.githooks/pre-commit)
  - [.githooks/pre-push](../../../../.githooks/pre-push)
  - [packages/di-effect-tooling/src/di_effect_tooling/evidence/session.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/evidence/session.py)
  - [scripts/run/policy/changes.py](../../../../scripts/run/policy/changes.py)
  - [scripts/run/policy/constants.py](../../../../scripts/run/policy/constants.py)
  - [scripts/run/policy/execution.py](../../../../scripts/run/policy/execution.py)
  - [tests/unit/scripts/test_pre_commit_hook.py](../../../../tests/unit/scripts/test_pre_commit_hook.py)
  - [tests/unit/scripts/test_pre_push_hook.py](../../../../tests/unit/scripts/test_pre_push_hook.py)
  - `tests/unit/scripts/test_run_policy.py`
  - [tests/unit/di_effect_tooling/test_evidence_session.py](../../../../tests/unit/di_effect_tooling/test_evidence_session.py)
  - [docs/guides/reference/autonomous-execution.md](../../../../docs/guides/reference/autonomous-execution.md)

- Interfaces, migrations, or operational risks:

  - new environment controls for hook or command heartbeat and timeout behavior must stay documented
    and backward-compatible by default
  - full-mode cache reuse is valid only for content-safe read-only steps and must not reduce proof
    scope
