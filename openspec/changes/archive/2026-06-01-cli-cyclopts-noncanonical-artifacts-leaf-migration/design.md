# Design: CLI Cyclopts Noncanonical Artifacts Leaf Migration

---

## Decision

Migrate `repo.check.artifacts.noncanonical` as the next Cyclopts pilot leaf. Keep the marker policy,
doc scan, fingerprint calculation, and cache-backed issue reporting unchanged. Limit the runtime
delta to command construction, shared config/log-json handling, command registry binding, and help
contract projection.

## Rationale

This command extends the artifact-policy pilot beyond a simple target-policy scan. It still has no
domain options and remains read-only, but it exercises the issue-check cache path and doc-path
resolution. That gives the Cyclopts migration a stronger proof without taking on mutating command
behavior or broad CLI replacement.

## Validation Strategy

- Focused noncanonical-artifact tests prove marker policy loading and the command's issue-check
  behavior remain intact.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check cli framework`, `repo check cli config`, and `repo check cli help-contract` prove the
  command-plane gates accept the migration.
