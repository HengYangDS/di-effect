# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted policy cache covers repo-owned lightweight surfaces

- GIVEN hosted GitHub or GitLab policy lanes run the shared cached policy profile
- WHEN hosted cache paths are declared
- THEN they MUST include repo-owned policy cache roots for docs, quality, and repo policy checks
- AND they MUST include singleton repo-owned policy cache files for CLI metadata, CLI governance,
  module layout, plugin schema, strict audits, BOM, markdownlint, and artifact-path marker checks

#### Scenario: hosted policy cache excludes heavyweight runtime directories

- GIVEN hosted GitHub or GitLab policy cache declarations are rendered
- WHEN cache paths are inspected
- THEN they MUST NOT declare the whole `var/cache` tree
- AND they MUST NOT declare heavyweight or volatile runtime cache directories for mypy, Ruff,
  pytest, Hypothesis, Python bytecode, grimp, import-linter, or changed-scope materialization

#### Scenario: hosted cache paths exist before cache upload

- GIVEN a hosted GitHub or GitLab policy job starts without restored policy cache payloads
- WHEN the job prepares cache state
- THEN it MUST create declared repo-owned policy cache roots with non-hidden sentinel entries
- AND it MUST initialize declared singleton fingerprint cache files with the current cache payload
  version before hosted cache save or upload observes them

#### Scenario: hosted cache finalization re-materializes declared singleton files

- GIVEN a hosted GitHub or GitLab policy job completes its policy commands
- WHEN hosted cache save or upload is about to observe declared policy cache paths
- THEN the job MUST re-run the shared policy cache surface initializer
- AND every declared singleton policy cache file MUST exist even if no policy check updated that
  cache during the job

#### Scenario: hosted GitLab policy cache has one writer

- GIVEN hosted GitLab jobs share the policy cache key and path set
- WHEN non-policy jobs restore policy cache state
- THEN those jobs MUST restore the cache without writing it back
- AND the policy job MUST be the only hosted GitLab job that can push updates for that policy cache

#### Scenario: hosted policy cache fingerprints are checkout-neutral

- GIVEN a hosted policy job restores cache entries created by a prior checkout with identical
  repo-owned inputs
- WHEN policy preflight evaluates cache keys and fingerprints for repo-owned cache surfaces
- THEN cache-hit predicates MUST NOT depend on checkout absolute paths or fresh checkout mtimes
- AND governed content changes MUST still invalidate the affected cache entry
