# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted GitLab dependency cache is separate from policy result cache

- GIVEN hosted GitLab jobs restore dependency and policy result caches
- WHEN cache keys and path sets are inspected
- THEN the pip/uv dependency download cache MUST use a separate key and path set from repo-owned
  policy result caches
- AND normal hosted GitLab jobs MAY write back the dependency download cache after dependency
  bootstrap
- AND normal hosted GitLab jobs MUST NOT write back repo-owned policy result cache paths

#### Scenario: hosted GitLab policy cache has one writer

- GIVEN hosted GitLab jobs share the policy result cache key and path set
- WHEN non-policy jobs restore policy result cache state
- THEN those jobs MUST restore the cache without writing it back
- AND the policy job MUST be the only hosted GitLab job that can push updates for that policy result
  cache
- AND hosted GitLab policy jobs MUST serialize cache writeback across concurrent pipelines
