# Design

## Decision

Use a bounded pilot rather than flipping the whole repository CLI framework. The root `di-effect`
command plane remains Typer-backed, while one command-plane leaf can declare `kind = "cyclopts_app"`
and delegate argument parsing to a Cyclopts `App`.

## Reuse

- Reuse the existing command-plane registry as the public command authority.
- Extend the existing CLI framework policy instead of creating a new Cyclopts registry.
- Reuse the existing help contract and CLI smoke gates for parity evidence.

## Boundaries

- `cyclopts_app` is allowed only for tool ids listed in `.config/tooling/repo/cli_framework.toml`.
- The pilot command keeps its business logic separate from parser construction.
- Compatibility for pydoclint's parser fork expectations stays inside the pydoclint runner. The
  repository does not patch global interpreter startup or make Cyclopts depend on a repo-local fork.
- Global replacement remains benchmark-gated across Python 3.12, 3.13, and 3.14.

## First Leaf

`repo.branch.promotion-policy` is a suitable first leaf because it has no domain options, has a
single status-check execution path, and is easy to prove through public help and smoke behavior.
