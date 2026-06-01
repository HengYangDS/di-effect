# Design: CLI Cyclopts Dependency Floor Leaf Migration

---

## Decision

Migrate `repo.check.dependencies.floor` as the next bounded Cyclopts pilot leaf. Keep requirements
file scanning, dependency parsing, minimum-version detection, skip behavior, and report rendering
unchanged. Limit the runtime delta to command construction, shared `--config` / `--config-section` /
`--log-json` handling, command registry binding, and help contract projection.

## Rationale

This command is a narrow dependency policy check. It is simpler than optional dependency usage
because it has no command-specific options and does not scan package source ASTs. That makes it a
better next leaf for continuing Cyclopts migration without expanding scope.

## Validation Strategy

- Focused dependency floor tests prove skip, success, and structured failure behavior.
- CLI config tests prove the migrated command satisfies the governed Cyclopts prepared-callback
  helper contract.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check dependencies floor`, `repo check cli framework`, `repo check cli config`,
  `repo check cli help-contract`, and `repo check cli smoke` prove command-plane gates accept the
  migration.
