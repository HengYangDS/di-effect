# Delta for Proof Lane Execution

---

## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted GitLab policy cache has one writer

- GIVEN hosted GitLab jobs share the policy cache key and path set
- WHEN non-policy jobs restore policy cache state
- THEN those jobs MUST restore the cache without writing it back
- AND the policy job MUST be the only hosted GitLab job that can push updates for that policy cache
- AND hosted GitLab policy jobs MUST serialize cache writeback across concurrent pipelines
