## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted policy cache path overrides are repo-root relative

- GIVEN a hosted policy job restores a repo-owned cache file under `var/cache`
- AND the policy step environment provides that cache path as relative path text
- WHEN policy preflight resolves the cache path from the environment
- THEN it MUST resolve the relative cache path against the repository root
- AND standard cache diagnostics for a valid restored payload MUST report `load_reason=ok`
