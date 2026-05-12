# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Hosted Docs Markdownlint Proof Uses Canonical Npx Fallback

Hosted documentation proof lanes MUST resolve markdownlint through the repository's canonical
external command discovery contract, preferring a local executable when present and falling back to
the tracked npx package in clean hosted runners.

#### Scenario: clean hosted docs runner lacks global markdownlint

- GIVEN a hosted docs job starts in a clean runner that does not provide `markdownlint-cli2` on
  `PATH`
- AND Node.js/npm is available for docs proof tooling
- WHEN the docs quality lane builds the markdownlint command
- THEN it MUST resolve the tracked `markdownlint-cli2` npx package through the shared npx command
  discovery helper
- AND it MUST NOT fail solely because a global `markdownlint-cli2` executable is absent

#### Scenario: local executable remains preferred

- GIVEN `markdownlint-cli2` is available on `PATH`
- WHEN the docs quality lane builds the markdownlint command
- THEN it MUST use that local executable directly
- AND it MUST NOT force npx when the executable is already available

#### Scenario: hosted docs emulation fronts the failure class

- GIVEN a change touches hosted docs job templates or docs quality-tool command resolution
- WHEN local closeout validation runs before publishing `dev` or `master`
- THEN it MUST run the rendered hosted GitLab docs job through
  `di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job docs`
- AND the emulator MUST expose missing hosted markdownlint bootstrap before remote CI publication

### Requirement: Hosted CI Emulators Fail Closed On Changed-Path Discovery

Hosted CI emulation MUST treat changed-path discovery as an authority boundary: if git metadata or
diff resolution fails, the relevant gate MUST run the broader proof lane or fail, not silently skip.

#### Scenario: copied linked worktree has unresolved gitdir metadata

- GIVEN GitLab local materializes a linked task worktree into a container
- AND the copied `.git` file points at a host gitdir that is unavailable inside the container
- WHEN the hosted job bootstrap starts
- THEN it MUST repair that copied git metadata into a synthetic local baseline for the emulator run
- AND it MUST NOT emit `fatal: not a git repository` and continue as if no files changed

#### Scenario: changed-path diff fails

- GIVEN a hosted GitLab or GitHub job uses changed-path filters to decide whether to run a proof
  lane
- WHEN the underlying `git diff` or `git diff-tree` command cannot produce changed paths
- THEN the job MUST run the broader relevant proof lane fail-closed
- AND it MUST NOT hide the failure behind a `grep ... || true` skip path

#### Scenario: declared cache path is initialized

- GIVEN a hosted GitLab job declares a policy cache path
- WHEN the job bootstrap initializes cache files before artifact/cache upload
- THEN it MUST initialize the same path that the job declares
- AND local emulator output MUST NOT warn about a missing declared cache file caused by a name
  mismatch
