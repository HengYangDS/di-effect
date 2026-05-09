# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Docker Shadow Execution Isolated And POSIX-Compatible

Docker-backed shadow execution MUST isolate default shadow worktrees per invocation, MUST use a
POSIX-compatible tracked entrypoint inside gate containers, MAY reuse one explicit shadow root only
when the active hook batch proves that the affected commands share the same host-visible repo
snapshot boundary, and MAY promote one repo-stable cached shadow root across invocations only when
the runtime records enough repo and Docker state to refresh that root before any subsequent
git-aware step observes host mutations.

#### Scenario: shadow materialization may reuse the source git object store through alternates

- GIVEN `di_effect_tooling.repo.autonomy.runtime.docker.shadow` materializes one shadow workspace
- AND the runtime can resolve the source git object directory for the active execution path
- WHEN it prepares the shadow repo metadata
- THEN it MAY omit `.git/objects/**` from the copied shadow snapshot
- AND it MUST write `.git/objects/info/alternates` so the shadow repo can still read the source
  object store
- AND git-aware proof commands inside the shadow repo MUST preserve the same observable repo
  behavior as the previous full-copy implementation

#### Scenario: shadow materialization falls back when alternates are unavailable

- GIVEN `di_effect_tooling.repo.autonomy.runtime.docker.shadow` cannot resolve the source git object
  directory
- WHEN it materializes the shadow workspace
- THEN it MUST fall back to copying git metadata, including the object store, into the shadow
  snapshot
- AND the proof lane MUST remain functionally equivalent to the pre-optimization runtime

#### Scenario: pre-commit reuses one prepared shadow root only until host mutation

- GIVEN `.githooks/pre-commit` runs its docker-backed semantic batch for one hook invocation
- AND the universal-gate mirror and the first pre-commit hook run observe the same host-visible repo
  snapshot
- WHEN the hook prepares one explicit shadow root for that batch
- THEN the mirror MAY reuse that prepared shadow root
- AND the first pre-commit hook run MAY reuse the same prepared root even when it subsequently syncs
  worktree edits back to the host
- BUT if the hook stages autofixed files on the host before another docker-backed rerun
- THEN the next rerun MUST rematerialize the explicit shadow root before executing again

#### Scenario: cached shadow roots refresh minimal repo state before cross-invocation reuse

- GIVEN `di_effect_tooling.repo.autonomy.runtime.docker.shadow` receives one explicit repo-stable
  shadow root that was prepared by an earlier invocation
- AND the runtime retained the previous source HEAD, dirty-path set, and Docker alternates metadata
  for that root
- WHEN a subsequent git-aware invocation requests refreshable reuse of that root
- THEN the runtime MUST refresh the changed worktree paths plus the minimal `.git` metadata contract
  required by the next git-aware step
- AND it MUST delete cached state and fall back to full materialization when any retained refresh
  prerequisite is missing, stale, or no longer matches the running gate container

#### Scenario: direct gate-container exec remains semantically equivalent to compose exec

- GIVEN the Docker gate service is already running and the runtime can resolve its container id
- WHEN a hook or script issues another Docker-backed proof command against that same service
- THEN the runtime MAY invoke the command through a direct `docker exec` path instead of
  `docker compose exec`
- AND forwarded environment variables and observable command behavior MUST remain equivalent to the
  compose-based contract
- AND the runtime MUST fall back to the compose-based path when container resolution is unavailable
