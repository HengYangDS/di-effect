# Design: CLI Cyclopts Dependency Lock Markers Leaf Migration

---

## Decision

Migrate `repo.check.dependencies.lock-markers` as the next bounded Cyclopts pilot leaf. Keep
requirements lock-file scanning, platform-specific package detection, marker validation, hint text,
and issue rendering unchanged. Limit the runtime delta to command construction, shared `--config` /
`--config-section` / `--log-json` handling, command registry binding, and help contract projection.

## Rationale

This command is narrower than dependency assembly or module-contract checks. It has no command-
specific options and its policy core is a small pure issue collector, which makes it a good next
leaf after dependency consistency and floor.

## Validation Strategy

- Focused lock-marker tests prove clean, missing-marker, wrong-marker, and ignored-line behavior.
- CLI config tests prove the migrated command satisfies the governed Cyclopts prepared-callback
  helper contract.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check dependencies lock-markers`, `repo check cli framework`, `repo check cli config`,
  `repo check cli help-contract`, and `repo check cli smoke` prove command-plane gates accept the
  migration.
