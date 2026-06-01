# Design: CLI Cyclopts Command Surface Leaf Migration

---

## Decision

Migrate `repo.check.policy.entrypoint-bootstrap` and `repo.check.policy.tool-shells` as sibling
bounded Cyclopts pilot leaves. Keep command-surface policy collectors, issue rendering, hint text,
and read-only scan behavior unchanged. Limit the runtime delta to command construction, shared
`--config` / `--config-section` / `--log-json` handling, command registry binding, and help contract
projection.

## Rationale

These commands form a small command-surface governance pair: one blocks noncanonical direct-run
bootstrap residue and one validates remaining package-owned tool-shell classification. They have no
command-specific options and already delegate policy logic to package-owned surface helpers, which
makes them suitable for a bounded Cyclopts pilot batch after the path policy leaves.

## Validation Strategy

- Focused command-surface CLI tests prove both commands delegate to their existing collectors and
  preserve issue-check exit behavior.
- CLI config tests prove both migrated commands satisfy the governed Cyclopts prepared-callback
  helper contract.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check policy entrypoint-bootstrap`, `repo check policy tool-shells`,
  `repo check cli framework`, `repo check cli config`, `repo check cli help-contract`, and
  `repo check cli smoke` prove command-plane gates accept the migration.
