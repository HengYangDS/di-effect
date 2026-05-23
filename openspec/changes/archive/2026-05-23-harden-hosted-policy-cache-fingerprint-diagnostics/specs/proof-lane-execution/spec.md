# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted policy cache surfaces are observable before policy preflight

- GIVEN a hosted GitHub or GitLab policy job restores policy cache state
- WHEN the job initializes cache surfaces and then starts the cached policy profile
- THEN it MUST emit a concise policy-cache surface summary that reports JSON file count, non-empty
  entry-file count, total cache entries, unreadable JSON count, byte size, stable entry digest, and
  a bounded sample of non-empty cache files
- AND it MUST emit a concise policy-cache fingerprint summary for the canonical agent-directives
  cache entry that reports cached fingerprint, current fingerprint, match status, and reason
- AND it MUST emit those summaries immediately before policy preflight runs
- AND it MUST enable policy preflight cache diagnostics so a warm cache with `cache=0/N` exposes
  whether entries were missing, disabled, stale, or not governed by a preflight policy
