# Design: CLI Cyclopts Optional Dependency Leaves Migration

---

## Decision

Migrate `repo.check.dependencies.optional-extras` and `repo.check.dependencies.optional-usage` as
sibling bounded Cyclopts pilot leaves. Keep their optional dependency policy cores unchanged and
limit the runtime delta to command construction, shared `--config` / `--config-section` /
`--log-json` handling, command registry binding, and help contract projection.

## Rationale

These commands are already dependency-governance proof tools for the Pydantic optionality boundary.
Migrating them after dependency consistency, floor, and lock markers closes a coherent dependency
slice instead of picking unrelated Typer surfaces. The commands are read-only and have small option
surfaces: `optional-extras` keeps `--root`, while `optional-usage` keeps `--verbose`.

## Validation Strategy

- Focused optional-extras tests prove clean, overlap, duplicate, invalid dependency, and `all` extra
  alignment behavior.
- Focused optional-usage tests continue to prove literal optional calls and registry-backed optional
  dependency detection.
- CLI config tests prove both migrated modules satisfy the governed Cyclopts prepared-callback
  helper contract.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check dependencies optional-extras`, `repo check dependencies optional-usage`,
  `repo check cli framework`, `repo check cli config`, `repo check cli help-contract`, and
  `repo check cli smoke` prove command-plane gates accept the migration.
