# Design: CLI Cyclopts Config Wiring Selfcheck Migration

---

## Decision

Migrate `repo.check.cli.config` as the next Cyclopts pilot leaf. Keep CLI config inspection,
fingerprint calculation, cache handling, and report emission unchanged. Limit the runtime delta to
command construction, shared config/log-json handling, command registry binding, and help contract
projection.

## Rationale

This command is the self-check for the config wiring contract used by migrated Cyclopts leaves. It
is a stronger proof than another artifact policy check because the migrated command must satisfy the
same checker it runs: its source must include the governed Cyclopts prepared-callback helper, the
explicit option names, and the explicit-options binding the checker requires.

## Validation Strategy

- Focused CLI config tests prove cache-backed issue reporting and config wiring inspection remain
  unchanged.
- CLI framework tests prove the pilot policy and command registry binding remain synchronized.
- Root command help tests and the help-contract lock prove the public command projection remains
  stable.
- `repo check cli framework`, `repo check cli config`, and `repo check cli help-contract` prove the
  command-plane gates accept the self-check migration.
