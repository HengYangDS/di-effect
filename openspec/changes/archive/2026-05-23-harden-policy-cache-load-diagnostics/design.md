# Design

## Decisions

- Keep `di_effect_tooling.cli.runtime_support.cache.load_cache_entries` as the compatibility facade
  for callers that only need entries.
- Move standard cache-entry schema interpretation into `cache_entries.py` so payload loading remains
  a single authority while `cache.py` stays below module-layout split thresholds.
- Treat non-standard preflight loaders as `custom_loader` in generic diagnostics; do not infer
  schema state for caches that do not use the shared fingerprint-cache JSON payload.
- Make diagnostics observational only. A payload that missed before this change must still miss
  after the change; the added fields explain why it missed.

## Rejected Alternatives

- Duplicating JSON inspection in preflight was rejected because it would create a second cache
  schema authority.
- Making version mismatches hit was rejected because cache versions are part of the validity
  contract.
- Expanding hosted cache initialization was rejected for this change because the observed ambiguity
  is in runtime interpretation, not cache surface creation.
