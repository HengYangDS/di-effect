# Design: CLI Cyclopts Path Policy Leaf Migration

---

## Decision

Migrate `repo.check.paths.glob-selectors` and `repo.check.paths.resolution-wrappers` as sibling
bounded Cyclopts pilot leaves. Keep the path policy collectors, issue rendering, hint text, and
read-only scan behavior unchanged. Limit the runtime delta to command construction, shared
`--config` / `--config-section` / `--log-json` handling, command registry binding, and help contract
projection.

## Rationale

These commands form a MECE path-policy pair: one governs native path-glob selector usage and one
governs redundant path-resolution wrappers. They have no command-specific options and already
delegate policy logic to package-owned surface helpers, which makes them suitable for a single small
Cyclopts migration batch after the dependency leaves.

## Validation Strategy

- Focused path CLI tests prove both commands delegate to their existing collectors and preserve
  issue-check exit behavior.
- CLI config tests prove both migrated commands satisfy the governed Cyclopts prepared-callback
  helper contract.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check paths glob-selectors`, `repo check paths resolution-wrappers`,
  `repo check cli framework`, `repo check cli config`, `repo check cli help-contract`, and
  `repo check cli smoke` prove command-plane gates accept the migration.
