# Proposal: Offline Pre-Commit Cache Preflight

---

## Why

The full local CI lane can start pre-commit and discover a missing upstream hook repository only
after pre-commit attempts a fetch. That behavior is unsuitable for deliberate offline operation and
obscures the actionable condition: which pinned cache entry is absent.

The pipeline needs an explicit offline mode that admits only already-cached remote hook
repositories,
fails before hook execution when a cache entry is absent, and leaves ordinary online execution
unchanged.

---

## What Changes

In scope:

- Add `di-effect ci pipeline --offline` for local offline proof execution.
- Read `.pre-commit-config.yaml` and verify each remote repository, revision, and
  dependency-specific
  cache entry without mutating the pre-commit store.
- Emit a structured `offline_precommit_cache_missing` result before hook execution when the cache is
  incomplete.
- Restrict Git protocols for the executed offline pipeline after a successful preflight.

Out of scope:

- Vendoring hook repositories, bypassing hooks, or representing a failed full CI lane as successful.
- Changing default online pipeline behavior or the tracked pre-commit configuration.
- Remote GitLab publication, probing, or recovery.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=offline-pre-commit-cache-admission; reuse=extend;
  change=the local CI pipeline gains an explicit cache-only preflight before offline pre-commit
  execution; facet:lifecycle=runtime; facet:surface=cli; facet:authority=repo-local;
  facet:execution=host,container; facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/pre_commit/run.py`
  - `tests/unit/di_effect_tooling/repo/ci/pipeline/test_control.py`
  - `tests/unit/di_effect_tooling/repo/pre_commit/test_run.py`

- Interfaces, migrations, or operational risks:

  - `--offline` is opt-in and fails closed when cache evidence is incomplete.
  - Cached source repositories remain necessary but do not vendor or replace pre-commit
    environments.
