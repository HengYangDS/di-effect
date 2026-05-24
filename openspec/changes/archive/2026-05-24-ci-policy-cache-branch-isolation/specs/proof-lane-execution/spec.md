# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted GitLab policy cache has one writer

- GIVEN hosted GitLab jobs restore dependency and policy result caches
- WHEN cache keys and policy cache resource groups are inspected
- THEN the repo-owned policy result cache key MUST include the GitLab ref slug
- AND non-policy jobs MUST restore the policy result cache without writing it back
- AND the policy job MUST be the only hosted GitLab job that can push updates for that ref-scoped
  policy result cache
- AND hosted GitLab policy jobs MUST serialize cache writeback within one ref
- AND hosted GitLab policy jobs from different refs MUST NOT share one global policy-cache resource
  group
