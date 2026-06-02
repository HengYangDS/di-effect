# Design: CLI Cyclopts Layout Python Leaves

---

## Decision

Migrate `repo.check.layout.governed-python`, `repo.check.layout.python-blank-lines`, and
`repo.check.layout.package-pyproject` to `kind = "cyclopts_app"` while Typer remains the active root
command-plane framework.

The command modules remain the behavioral owners. The migration changes only CLI binding,
command-plane registration, and proof surfaces. Existing changed-scope resolution, explicit path
selection, module-layout coverage detection, consecutive blank-line detection, and package pyproject
rendering checks stay in their current modules.

## Reuse

- `reuse=extend`: use `cyclopts_app_main(...)` for leaf command entrypoints.
- `reuse=extend`: use the governed Cyclopts prepared-callback helper for shared `--config`,
  `--config-section`, and `--log-json` controls.
- `reuse=extend`: keep `.config/tooling/repo/cli_framework.toml` as the bounded pilot list.
- `reuse=extend`: keep the command registry as the public command binding authority.
- `reuse=extend`: keep existing layout check helpers as behavioral authority.

## Boundary

This is not a global CLI framework replacement. Cyclopts remains a bounded leaf-command pilot until
the repository has command inventory parity, help and exit-code parity, shell completion parity, and
benchmark evidence across supported Python minor lanes.

`repo.check.layout.module-layout` stays out of this batch because it owns the broader module-layout
schema and normalization surface. Pulling it into the same change would mix command adapter
migration with layout governance behavior.

## Proof

Closure requires:

- focused tests proving the three layout commands are declared Cyclopts pilot bindings,
- CLI framework policy tests proving the pilot list and registry kind stay synchronized,
- CLI config tests proving each migrated module uses the governed Cyclopts prepared-callback helper,
- layout command tests proving callback payloads still reach the existing check kernels,
- callable command registry tests proving the migrated commands no longer rely on callable binding,
- refreshed CLI help contract for the intentional public help-option shape,
- behavior smoke for the three migrated commands,
- `di-effect repo check cli framework`,
- `di-effect repo check cli config`,
- `di-effect repo check cli help-contract`,
- `di-effect repo check cli smoke`,
- OpenSpec validation and post-archive gates.
