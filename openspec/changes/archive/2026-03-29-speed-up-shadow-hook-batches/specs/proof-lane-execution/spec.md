# Delta for proof-lane-execution

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Docker Shadow Execution Isolated And POSIX-Compatible

Docker-backed shadow execution MUST isolate default shadow worktrees per invocation, MUST use a
POSIX-compatible tracked entrypoint inside gate containers, and MAY reuse one explicit shadow root
only when the active hook batch proves that the affected commands share the same read-only repo
snapshot boundary.

#### Scenario: serial read-only hook checks reuse one prepared shadow root segment

- GIVEN a hook stage contains consecutive serial read-only commands against the same tracked repo
  snapshot
- AND those commands are explicitly marked safe to share one shadow root
- WHEN the stage executes through Docker-backed shadow execution
- THEN the hook MAY prepare one explicit shadow root for that serial segment and reuse it across
  the consecutive commands
- AND each reused command MUST skip re-materializing that already-prepared shadow root
- AND the hook MUST clean the shared shadow root before crossing into a non-reusable or
  host-executed step

#### Scenario: shadow snapshot discovery merges tracked and untracked git probes

- GIVEN `scripts.run.run_docker_shadow_exec` materializes one shadow workspace
- WHEN it resolves the repo file snapshot before building the tar stream
- THEN it MAY collect tracked and untracked repo files through one combined
  `git ls-files --cached --others --exclude-standard -z` probe
- AND it MUST still include both tracked and untracked repo files, required git metadata, and
  retained runtime artifact inputs in the final snapshot

#### Scenario: sync-back delta discovery reuses one porcelain-status probe

- GIVEN `scripts.run.run_docker_shadow_exec` runs with `--sync-back worktree`
- WHEN it inspects the shadow repo to decide which paths to copy back or delete on the host
- THEN it MAY derive modified, deleted, untracked, and rename results from one
  `git status --porcelain=v1 -z --untracked-files=all` probe
- AND rename results MUST still preserve delete-old plus copy-new semantics
- AND the copy-back phase MUST preserve the same host-visible worktree result as the previous
  multi-probe implementation
