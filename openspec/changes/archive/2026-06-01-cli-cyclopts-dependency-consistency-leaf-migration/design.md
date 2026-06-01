# Design: CLI Cyclopts Dependency Consistency Leaf Migration

---

## Decision

Migrate `repo.check.dependencies.consistency` as a bounded Cyclopts pilot leaf. Keep dependency
metadata collection, package inventory parsing, conflict detection, and structured report rendering
unchanged. Limit the runtime delta to command construction, shared `--config` / `--config-section` /
`--log-json` handling, command registry binding, and help contract projection.

## Rationale

This command is a dependency-governance check rather than another documentation-only policy check.
It exercises package metadata scanning and structured failure reports while remaining read-only and
low risk. That makes it a good next pilot: it advances the Cyclopts migration into dependency
governance without broadening scope into package mutation or global CLI replacement.

## Validation Strategy

- Focused dependency consistency tests prove success, metadata-error, and structured failure
  behavior remain bound to the existing checker helpers.
- CLI config tests prove the migrated command satisfies the governed Cyclopts prepared-callback
  helper contract.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check dependencies consistency`, `repo check cli framework`, `repo check cli config`,
  `repo check cli help-contract`, and `repo check cli smoke` prove command-plane gates accept the
  migration.
