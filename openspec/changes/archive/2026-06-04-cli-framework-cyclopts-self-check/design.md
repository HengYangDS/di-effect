# Design: CLI Framework Cyclopts Self-Check

---

## Decision

Migrate `repo.check.cli.framework` as a bounded Cyclopts pilot leaf. Keep the framework inspection
runtime unchanged and limit the implementation delta to command construction, shared config/log-json
handling, registry binding, help contract projection, and policy snapshot tests.

## Rationale

`repo.check.cli.framework` is the self-check for CLI framework governance. Moving this command next
is higher value than migrating another ordinary policy leaf because it proves the governance command
can satisfy the same Cyclopts pilot rules it enforces:

- the command registry must declare `kind = "cyclopts_app"`;
- `.config/tooling/repo/cli_framework.toml` must list the command in `pilot_command_tool_ids`;
- the module must use `prepare_cyclopts_callback_args(...)` for config/env defaults;
- `repo.check.cli.config` must accept the command's config wiring;
- help-contract and smoke gates must continue to prove public command behavior.

## Behavior Preservation

- `--root` remains the repository root override for the inspection.
- Repeated `--path` remains the pathspec selector for framework scanning.
- The default pathspecs still come from `.config/tooling/repo/cli_framework.toml`.
- Fingerprint/cache-backed issue reporting remains owned by the existing helper.
- Migration proof-gate validation and Cyclopts pilot binding validation remain unchanged.
- The command keeps the public path `di-effect repo check cli framework`.
- The command does not introduce a new root executable, alias shell, or wrapper module.

## Proof Shape

- Registry proof: `repo.check.cli.framework` declares `kind = "cyclopts_app"`.
- Authority proof: `.config/tooling/repo/cli_framework.toml` lists `repo.check.cli.framework` in
  `pilot_command_tool_ids`.
- Entrypoint proof: focused tests invoke the command through its Cyclopts `main([...])` entrypoint
  with `--root`, repeated `--path`, and config defaults.
- Config proof: the CLI config self-check accepts the migrated module's governed Cyclopts callback
  helper contract.
- Behavior proof: `repo.check.cli.framework`, `repo.check.cli.config`,
  `repo.check.cli.help-contract`, and `repo.check.cli.smoke` remain clean after the migration.

## Risk Controls

- The migrated command is read-only and cache-backed.
- Business logic is not moved or renamed.
- Existing policy-loader snapshot tests are updated with the new pilot command id.
- Existing command registry tests keep callable-only checks from accidentally covering this command.
- Help lock updates are generated through the tracked help-contract tool rather than edited by hand.
