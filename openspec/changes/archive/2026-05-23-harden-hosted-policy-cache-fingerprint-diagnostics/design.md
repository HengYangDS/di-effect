# Design: Hosted Policy Cache Fingerprint Diagnostics

---

## Boundary

The shared policy-cache surface initializer remains the only CI-owned cache inspection point. The
new diagnostics are read-only summaries over the same repo-owned cache payload shape; GitHub and
GitLab keep one implementation.

## Diagnostic Shape

The existing surface summary gains `entry_digest`, a stable SHA-256 digest over sorted
`cache-file/key/fingerprint/output-digest` tuples. This proves whether two hosted jobs restored the
same logical cache entries without dumping the whole payload.

The initializer also emits a separate `Policy cache fingerprint summary` for the canonical
`agent-directives` entry:

- `cached`: fingerprint stored in `var/cache/repo/agent_directives.json`
- `current`: fingerprint computed from current repo inputs
- `match`: `yes`, `no`, or `unknown`
- `reason`: `match`, `cached_key_missing`, `fingerprint_mismatch`, or an import/compute failure

## Invariants

- Cache keys, paths, entry schema, and hit predicates are unchanged.
- Diagnostics stay opt-in through `DI_EFFECT_POLICY_CACHE_SURFACE_DIAGNOSTICS`.
- Import or fingerprint failures are reported as `unknown` instead of failing cache-surface
  initialization.
