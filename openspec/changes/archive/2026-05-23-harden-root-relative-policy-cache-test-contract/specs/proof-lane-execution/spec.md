# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted policy cache fingerprints are checkout-neutral

- GIVEN a hosted policy job restores cache entries created by a prior checkout with identical
  repo-owned inputs
- WHEN policy preflight evaluates cache keys and fingerprints for repo-owned cache surfaces
- THEN persisted cache keys and cache-hit predicates MUST NOT depend on checkout absolute paths or
  fresh checkout mtimes
- AND governed content changes MUST still invalidate the affected cache entry
