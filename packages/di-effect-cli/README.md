# di-effect-cli

CLI helpers for di-effect.

---

## Commands

The `di-effect` console script is a [Cyclopts](https://cyclopts.readthedocs.io/) app:

- `di-effect doctor graph`, `doctor plan`, `doctor plugins`: inspect an injector's dependency graph,
  its plan cache, and the discovered CLI plugins.
- `di-effect resources <command>`: resolve, check and maintain resource packs.
- `di-effect init --plugin-name <name>`: scaffold a CLI plugin (`--plugin-dir`, `--dry-run`,
  `--force`).
- `di-effect --install-completion`: install shell completion (`--shell`, `--output`).
- `--log-json` switches log records and error reports to JSON for every command.

## Plugins

A distribution adds a command by registering a Cyclopts app in the `di_effect_cli.plugins`
entry-point group; the entry name becomes the command name. `di-effect-orchestration` registers
`orchestration`, which serves `di-effect orchestration task invoke`.

## Modules

- `di_effect_cli.console`
- `di_effect_cli.doctor`
- `di_effect_cli.resources`

---

## Release history

- [CHANGELOG.md](../../CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
