# Design

## Profile Boundary

`fast-cached` is the changed-scope counterpart to `full-cached`. It selects fast policy defaults,
keeps docs, mypy, CLI, and Mermaid checks in changed-scope mode, and composes the existing
`policy-cache-enabled` environment set. Cache variables remain single-sourced in that env set.

## Lane Wiring

Hosted GitHub and GitLab fast policy commands pass both the explicit fast mode and the profile:

```sh
di-effect policy run --mode "${mode}" --profile fast-cached ...
```

Local fast CI keeps its local policy mode because that mode is part of the local pipeline contract,
but it also passes `--profile fast-cached` so the same cache env set is active. Changed-scope
pre-push policy uses the same profile with its governance-facts manifest.

## Alternatives Rejected

- Reuse `full-cached` for fast lanes: rejected because it carries full-scope defaults and would make
  the command text semantically misleading.
- Add a second cache env block under the fast profile: rejected because policy cache variables
  already have an SSOT in `policy-cache-enabled`.
- Cache all of `var/cache`: rejected because hosted CI should persist only lightweight repo-owned
  cache surfaces.
