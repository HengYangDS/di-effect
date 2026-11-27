---
subject: di-effect:guides:reference:runbook-registry
role: reference
state: active
relations:
  part_of: README.md
---

# Command Reference

The commands that exist in this repository today, one line each. Run the `mise` and Nox commands
from the checkout root. [CONTRIBUTING.md](../../../CONTRIBUTING.md) gives the setup steps and says
what a pass of each session proves.

## Toolchain tasks

`.config/mise/config.toml` defines three tasks.

| Command              | What it does                                                                    |
| -------------------- | ------------------------------------------------------------------------------- |
| `mise run bootstrap` | Creates `.venv` from `uv.lock` with every package and the test and check tools. |
| `mise run check`     | Runs the Nox sessions `lint`, `imports`, `deps` and `tests-3.12`.               |
| `mise run fix`       | Runs the Nox session `fix`.                                                     |

## Nox sessions

`noxfile.py` defines the sessions. Run one with `uv run --frozen python -m nox -s <session>`.

| Session                                  | What it runs                                                                                               |
| ---------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `lint`                                   | `ruff check` and `ruff format --check` on the checkout. It changes no file.                                |
| `fix`                                    | `ruff check --fix` and `ruff format` on the checkout.                                                      |
| `imports`                                | `lint-imports` with the contract in `.config/checks/import-linter/import-linter.toml`.                     |
| `deps`                                   | `deptry` on the source tree of each package.                                                               |
| `types`                                  | `ty check` on the source tree of each package.                                                             |
| `tests-3.12`, `tests-3.13`, `tests-3.14` | pytest on the test tree with that interpreter, with JUnit and branch coverage reports.                     |
| `coverage`                               | Combines the coverage data of the `tests-*` sessions and reports it against the floor.                     |
| `audit`                                  | `pip-audit` on every locked requirement, with the exceptions in `.config/checks/pip-audit/policy.toml`.    |
| `services`                               | pytest on the `connectors`, `e2e` and `lineage` directories of `tests/services`. It needs a Docker daemon. |

Arguments after `--` go to pytest in a `tests-*` session and replace the default test paths in
`services`.

## `di-effect` commands

The `di-effect-cli` package installs the `di-effect` console script. Every command accepts `--help`
and `--log-json`.

| Command                                                              | What it does                                                                          |
| -------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `di-effect doctor graph`                                             | Reports the dependency graph of an injector factory; exports it as JSON or Mermaid.   |
| `di-effect doctor plan`                                              | Reports the plan cache of an injector factory; prunes, exports or imports a snapshot. |
| `di-effect doctor plugins`                                           | Reports the load status of the CLI plugins.                                           |
| `di-effect init --plugin-name <name>`                                | Creates a CLI plugin scaffold.                                                        |
| `di-effect orchestration task invoke --task <name> --callable <ref>` | Runs one compiled orchestration task.                                                 |
| `di-effect resources lock`                                           | Generates the resource registry and lock files from the packs.                        |
| `di-effect resources check`                                          | Checks that the registry and lock files match the packs.                              |
| `di-effect resources health`                                         | Runs the registry, schema, URI and location checks in order.                          |
| `di-effect resources schema`                                         | Validates manifests, metadata, registry, lock and pack sources against the schemas.   |
| `di-effect resources uris`                                           | Validates the resource URIs that files of the checkout reference.                     |
| `di-effect resources locations`                                      | Validates resource placement and registry coverage.                                   |
| `di-effect resources plugin-manifest-schema`                         | Checks that the plugin manifest schema is consistent.                                 |
| `di-effect resources resolve <identifier>`                           | Resolves a resource identifier.                                                       |
| `di-effect resources init-pack --name <name>`                        | Scaffolds a resource pack with manifest and metadata stubs.                           |
| `di-effect resources add --name <name>`                              | Adds a resource file to a pack and refreshes the registry and lock.                   |
| `di-effect resources metadata --uri <uri>`                           | Overrides metadata attributes of one resource in a pack.                              |
| `di-effect resources sources-list`                                   | Lists the configured pack sources.                                                    |
| `di-effect resources sources-add --root <path>`                      | Adds a pack source to the sources configuration.                                      |
| `di-effect resources audit`                                          | Summarizes the resource audit log by one field.                                       |

[resources/README.md](../../../resources/README.md) describes the packs, the registry and the lock.
