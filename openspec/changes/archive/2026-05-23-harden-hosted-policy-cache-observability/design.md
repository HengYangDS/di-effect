# Design: Hosted Policy Cache Observability

---

## Boundary

The shared policy-cache surface initializer remains the only CI-owned script that materializes
hosted policy cache roots and singleton fingerprint files. Diagnostics are an optional mode on that
same script, so GitHub and GitLab do not grow separate cache-inspection logic.

## Diagnostic Shape

The summary intentionally reports cache-surface facts, not policy outcomes:

- `json_files`: initialized or restored cache payloads that use the repo-owned `entries` shape
- `entry_files`: cache payloads with at least one entry
- `entries`: total restored cache entries
- `unreadable_json`: malformed or unreadable JSON files under `var/cache`
- `bytes`: total bytes for cache payloads with the repo-owned `entries` shape
- `sample`: bounded non-empty cache-file sample for log triage

Policy preflight diagnostics remain owned by the policy runtime. The hosted lane enables them only
to connect the pre-policy cache-surface facts to per-step hit, miss, disabled, or missing-policy
classifications.

## Invariants

- Cache keys, cache paths, and fingerprint predicates are unchanged.
- The policy job remains the only GitLab writer for the hosted policy cache.
- Non-policy hosted jobs can run the initializer without emitting diagnostics because the
  diagnostics mode is opt-in through environment variables.
