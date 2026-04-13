# Design: Defer CLI Framework Imports

______________________________________________________________________

## Context

`di_effect_tooling.cli.runtime` currently mixes two responsibilities:

- shared runtime/error helpers used by CLI and non-CLI repo tooling paths
- direct `click` / `typer` framework access for CLI construction

Because the framework imports happen eagerly at module import time, any downstream module that only
needs `CLIError` or `run_app` becomes transitively dependent on parser frameworks. This leaked into
repository checks during validation, where `check_assembly_dependency_contracts` could not load in a
minimal environment unless `click` and `typer` were installed first.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep the public `di_effect_tooling.cli.runtime` surface stable.
- Remove eager CLI framework imports from non-CLI code paths.
- Prove the decoupling with targeted unit tests and validation imports.

**Non-Goals:**

- Replace the CLI framework stack.
- Split every CLI script into a new framework package.
- Redesign the full repo bootstrap process in this slice.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - active change artifacts under `openspec/changes/defer-cli-framework-imports/`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `di_effect_tooling.cli.runtime` as the canonical repo-local CLI runtime surface
  - repo-local check helpers and targeted pytest coverage

- Rejected parallel workflow:

  - Keep a second non-CLI runtime helper module beside the existing `cli.runtime` surface. This was
    rejected because it would add another public concept instead of shrinking the current kernel
    surface.

- Simplest stable owner model:

  - `kernel` already owns repository core and bootstrap behavior, so the dependency leak belongs
    there instead of spawning a new execution-specific capability.

______________________________________________________________________

## Decisions

- Replace eager `click` / `typer` module imports with deferred proxies in `cli.runtime`.
- Keep `click` and `typer` export names stable so existing CLI entrypoints do not need rewrites.
- Refactor `run_app` to resolve click-specific exception classes dynamically instead of using eager
  `except click...` clauses.
- Add regression coverage for both deferred framework loading and downstream non-CLI imports.

______________________________________________________________________

## Risks / Trade-offs

- Risk: deferred exception handling could change how click exceptions are normalized.
  Mitigation: keep the same exit-code logic and cover click-specific cases in existing runtime
  tests.
- Risk: some code may implicitly rely on eager import side effects from `click` or `typer`.
  Mitigation: retain the same exported names and trigger imports on first attribute access.

______________________________________________________________________

## Migration Plan

- Update `cli.runtime` to use deferred framework loading.
- Add unit tests for lazy loading and non-CLI import safety.
- Run targeted kernel/runtime and package-isolation validations.

______________________________________________________________________

## Open Questions

- None for this slice.
