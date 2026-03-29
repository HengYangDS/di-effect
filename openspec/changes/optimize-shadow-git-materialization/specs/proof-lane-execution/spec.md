# Proof Lane Execution Specification Delta

---

## MODIFIED Requirements

### Requirement: Docker Shadow Execution Isolated And POSIX-Compatible

Docker-backed shadow execution MUST isolate default shadow worktrees per invocation, MUST use a
POSIX-compatible tracked entrypoint inside gate containers, and MAY reuse one explicit shadow root
only when the active hook batch proves that the affected commands share the same read-only repo
snapshot boundary.

#### Scenario: shadow materialization may reuse the source git object store through alternates

- GIVEN `scripts.run.run_docker_shadow_exec` materializes one shadow workspace
- AND the runtime can resolve the source git object directory for the active execution path
- WHEN it prepares the shadow repo metadata
- THEN it MAY omit `.git/objects/**` from the copied shadow snapshot
- AND it MUST write `.git/objects/info/alternates` so the shadow repo can still read the
  source object store
- AND git-aware proof commands inside the shadow repo MUST preserve the same observable repo
  behavior as the previous full-copy implementation

#### Scenario: shadow materialization falls back when alternates are unavailable

- GIVEN `scripts.run.run_docker_shadow_exec` cannot resolve the source git object directory
- WHEN it materializes the shadow workspace
- THEN it MUST fall back to copying git metadata, including the object store, into the
  shadow snapshot
- AND the proof lane MUST remain functionally equivalent to the pre-optimization runtime
