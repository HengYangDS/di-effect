# Design

## Shared Initializer

The hosted cache initializer lives at `.config/ci/ensure_policy_cache_surfaces.sh`. It owns the
repo-owned policy cache roots, keep files, and singleton fingerprint cache file versions. GitLab and
GitHub templates call this script instead of duplicating the cache file list inline.

## Restore And Save Boundaries

The initializer runs after hosted cache restore so policy steps can consume restored files, and runs
again in finalization/after-script paths so cache save observes every declared path.

This treats cache path existence as a hosted CI lifecycle contract rather than an incidental side
effect of a particular policy check writing a cache entry.

Template tests assert the cache surface semantics rather than formatter-specific shell spacing, so
`shfmt` cannot desynchronize the checked-in script from the hosted CI contract.

## Alternatives Rejected

- Keep only before-script initialization: rejected because policy or cleanup steps can leave
  singleton files absent by cache-save time.
- Add empty placeholder files per missing warning in the templates: rejected because it duplicates
  the cache surface list and version mapping.
- Cache the whole `var/cache` tree: rejected because heavyweight runtime caches remain intentionally
  out of the hosted policy cache contract.
