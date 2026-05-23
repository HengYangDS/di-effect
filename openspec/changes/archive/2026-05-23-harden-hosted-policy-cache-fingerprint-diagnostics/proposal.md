# Proposal: Harden Hosted Policy Cache Fingerprint Diagnostics

---

## Why

Hosted policy logs now prove that repo-owned cache JSON files exist before policy preflight, but a
warm run can still report `cache=0/N`. Entry counts cannot distinguish a stale cache archive from a
cache-hit predicate or fingerprint mismatch.

The repository needs a bounded diagnostic that exposes stable cache-entry identity and the canonical
agent-directives cached/current fingerprint comparison without changing cache keys or cache
invalidation semantics.

## What Changes

In scope:

- Extend the shared hosted policy-cache surface initializer with a stable cache-entry digest.
- Emit a bounded agent-directives fingerprint summary alongside the existing surface summary.
- Update CI diagnosis guidance and focused template tests.

Out of scope:

- Changing policy-cache keys, paths, or hit predicates.
- Persisting heavyweight runtime caches.
- Replacing the GitLab Runner cache backend.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-policy-cache-fingerprint-diagnostics; reuse=extend;
  change=hosted policy lanes expose cache-entry identity and canonical agent-directives
  cached/current fingerprint comparison before cached policy execution; facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `.config/ci/ensure_policy_cache_surfaces.sh`
  - `.config/ci/README.md`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - Hosted policy logs gain two bounded diagnostic fields/lines.
  - Cache contents and invalidation semantics are unchanged.
