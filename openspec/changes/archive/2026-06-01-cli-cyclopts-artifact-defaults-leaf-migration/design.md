# Design: CLI Cyclopts Artifact Defaults Leaf Migration

---

## Decision

Migrate `repo.check.artifacts.defaults` as the next Cyclopts pilot leaf. Keep the artifact-default
policy owner and scanning behavior unchanged, and limit the CLI delta to command construction,
shared config/log-json handling, command registry binding, and help contract projection.

## Rationale

This command proves a different shape from the existing pilots. It is not a branch-governance
command and it is not a changed-scope projector; it is a no-domain-option policy check that still
needs the command-plane controls every governed CLI leaf must expose. That makes it a useful next
step without taking on mutating branch or worktree behavior.

## Validation Strategy

- Focused policy tests prove the target scanning behavior remains unchanged.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check cli framework`, `repo check cli config`, and `repo check cli help-contract` prove the
  command-plane gates accept the migration.
