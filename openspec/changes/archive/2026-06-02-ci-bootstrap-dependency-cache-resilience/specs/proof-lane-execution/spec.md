## MODIFIED Requirements

### Requirement: Emulator Bootstrap Warnings Are Owned Or Classified

Local emulator proof lanes MUST make repo-owned bootstrap warnings actionable before remote
publication, and MUST NOT hide command failures while suppressing known legacy-tool noise.

#### Scenario: empty cache directories use visible GitLab sentinels

- GIVEN a hosted GitLab job starts with empty pip, uv, and Node archive cache directories
- WHEN the CI bootstrap prepares repo-local cache paths
- THEN the bootstrap MUST seed those cache directories with GitLab-matchable non-hidden sentinel
  entries before GitLab cache upload
- AND cleanup-capable jobs MUST re-seed those cache directories after the job script and before
  GitLab archives caches
- AND the job MUST NOT emit repo-owned `no matching files` warnings for those cache paths

### Requirement: Hosted GitLab Proof Lanes Bootstrap Dependencies Through Shared Cache-Aware Helpers

Hosted GitLab proof lanes MUST acquire missing system packages and secondary runtimes through
repo-owned bootstrap helpers that bound transient network failures, preserve cacheable dependency
artifacts, and keep generated CI projections aligned with the tracked template.

#### Scenario: checkout bootstrap uses the shared system package helper

- GIVEN a hosted GitLab job starts from a slim Python container without `git` or CA certificates
- WHEN the shared GitLab bootstrap detects missing system packages
- THEN it MUST invoke the repo-owned system package helper
- AND the helper MUST retry supported package managers with a bounded attempt budget
- AND apt index warnings such as failed fetches or ignored index files MUST be treated as retryable
  failures before package install proceeds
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
