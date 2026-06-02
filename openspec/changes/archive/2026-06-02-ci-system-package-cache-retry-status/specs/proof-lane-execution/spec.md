## MODIFIED Requirements

### Requirement: Hosted GitLab Proof Lanes Bootstrap Dependencies Through Shared Cache-Aware Helpers

Hosted GitLab proof lanes MUST acquire missing system packages and secondary runtimes through
repo-owned bootstrap helpers that bound transient network failures, preserve cacheable dependency
artifacts, and keep generated CI projections aligned with the tracked template.

#### Scenario: checkout bootstrap uses the shared system package helper

- GIVEN a hosted GitLab job starts from a slim Python container without `git` or CA certificates
- WHEN the shared GitLab bootstrap detects missing system packages
- THEN it MUST invoke the repo-owned system package helper
- AND the helper MUST retry supported package managers with a bounded attempt budget
- AND the helper MUST preserve failed command exit status across retry logging and final exit
- AND the helper MUST persist apt lists and package archives under the hosted dependency cache
- AND apt index warnings such as failed fetches or ignored index files MUST be treated as retryable
  failures before package install proceeds when no restored apt list cache exists
- AND a restored apt list cache MAY be used after transient apt index warnings so warm hosted jobs
  do not fail solely because the package index endpoint is temporarily unreachable
- AND generated `.gitlab-ci.yml` and local GitLab emulator surfaces MUST preserve the same package
  bootstrap contract

#### Scenario: Node runtime bootstrap prefers a verified dependency cache artifact

- GIVEN a hosted GitLab job requires Node/npm for docs, pre-commit, architecture, or LikeC4 proof
- WHEN the requested Node major is not already available
- THEN CI bootstrap MUST prefer the official Node Linux binary archive cached under `var/cache/node`
- AND the archive MUST be verified against the official `SHASUMS256.txt` before extraction
- AND extracted `node`, `npm`, and `npx` executables MUST be linked into the stable CI tool bin
- AND NodeSource apt installation MAY remain only as a fallback path
- AND hosted GitLab dependency cache MUST persist the Node archive cache separately from policy
  result caches

### Requirement: Hosted Policy Lanes Persist Repo-Owned Cache Surfaces

Hosted GitHub and GitLab policy lanes MUST persist the lightweight repo-owned cache surfaces that
the shared cached policy profile uses, and MUST NOT declare heavyweight interpreter, test, or
third-party tool runtime cache directories as hosted policy cache paths.

#### Scenario: hosted GitLab dependency cache is separate from policy result cache

- GIVEN hosted GitLab jobs restore dependency and policy result caches
- WHEN cache keys and path sets are inspected
- THEN the pip/uv/Node/apt dependency cache MUST use a separate key and path set from repo-owned
  policy result caches
- AND normal hosted GitLab jobs MAY write back the dependency download cache after dependency
  bootstrap
- AND normal hosted GitLab jobs MUST NOT write back repo-owned policy result cache paths
