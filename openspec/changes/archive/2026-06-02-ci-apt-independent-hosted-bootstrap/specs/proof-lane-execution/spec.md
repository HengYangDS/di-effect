## MODIFIED Requirements

### Requirement: Hosted GitLab Proof Lanes Bootstrap Dependencies Through Shared Cache-Aware Helpers

Hosted GitLab proof lanes MUST acquire missing system packages and secondary runtimes through
repo-owned bootstrap helpers that bound transient network failures, preserve cacheable dependency
artifacts, avoid cold Debian apt dependency for default proof-lane startup, and keep generated CI
projections aligned with the tracked template.

#### Scenario: default proof lanes start from an apt-independent Python runtime image

- GIVEN a hosted GitLab default proof lane starts on the active runtime floor
- WHEN the job reaches shared checkout bootstrap
- THEN the default hosted image MUST already provide `git`, `curl`, and CA certificates
- AND the checkout bootstrap MUST invoke the shared system-package helper only for missing tools
- AND Debian apt availability MUST NOT be a cold precondition before repo validation can start
- AND the Python portability matrix MUST remain on `python:${PYTHON_VERSION}` lanes for 3.12, 3.13,
  and 3.14

#### Scenario: checkout bootstrap uses the shared system package helper as fallback

- GIVEN a hosted GitLab job starts without `git` or CA certificates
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

#### Scenario: Node runtime bootstrap avoids unconditional system package installation

- GIVEN a hosted GitLab job requires Node/npm for docs, pre-commit, architecture, or LikeC4 proof
- AND `curl` and CA certificates are already available in the job image
- WHEN the requested Node major is not already available
- THEN CI bootstrap MUST prefer the official Node Linux binary archive cached under `var/cache/node`
- AND it MUST NOT invoke system package installation for already available `curl` or CA certificates
- AND the archive MUST be verified against the official `SHASUMS256.txt` before extraction
- AND extracted `node`, `npm`, and `npx` executables MUST be linked into the stable CI tool bin
- AND NodeSource apt installation MAY remain only as a fallback path
- AND hosted GitLab dependency cache MUST persist the Node archive cache separately from policy
  result caches

#### Scenario: ShellCheck runtime bootstrap prefers cached official binaries

- GIVEN hosted pre-commit needs the system `shellcheck` binary
- WHEN ShellCheck is not already on `PATH`
- THEN CI bootstrap MUST prefer the official Linux ShellCheck release archive cached under
  `var/cache/shellcheck`
- AND the installed binary MUST be linked into the stable CI tool bin before pre-commit hooks run
- AND apt or apk package installation MAY remain only as a fallback path
- AND hosted GitLab dependency cache MUST persist the ShellCheck archive cache separately from
  policy result caches

#### Scenario: Mermaid browser bootstrap is selected only for Mermaid render risk

- GIVEN a fast hosted GitLab diff changes CI bootstrap files without changing Mermaid render config,
  Mermaid render implementation, docs policy Mermaid runtime, or Markdown Mermaid content
- WHEN Mermaid browser bootstrap evaluates the changed paths
- THEN it MUST skip Chromium installation
- AND generic `.config/ci` changes MUST NOT force an apt browser install
