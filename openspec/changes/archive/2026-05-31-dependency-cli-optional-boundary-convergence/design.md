# Design: dependency-cli-optional-boundary-convergence

## Decision

Extend the existing CI runtime and optional dependency policy checks. The current policy owners are
already correct:

- `.config/tooling/repo/optional_dependencies.toml` owns the Pydantic optional-runtime decision.
- `pyproject.toml` owns optional requirement profile grouping.
- `.config/requirements/requirements-optional-pydantic*.{txt,lock}` are generated projections.
- `.config/ci/templates/hosted/*` and the generated hosted CI files are runtime proof projections.
- `.config/tooling/repo/cli_framework.toml` keeps Typer active and Cyclopts benchmark-gated.

Adding another checker or prose-only runbook would duplicate authority. The tighter boundary is to
make the existing checkers compose these owner surfaces.

## Boundary

The Pydantic boundary proof checks only active owner/projection files:

- `packages/<owner-package>/pyproject.toml`;
- root `pyproject.toml` optional requirement profiles;
- generated optional Pydantic requirement `.txt` and `.lock` files;
- hosted GitLab and GitHub optional Pydantic smoke jobs.

It does not rewrite locks or require profile source `.txt` files to list Pydantic directly, because
profile locks may receive Pydantic transitively from profile packages. The lock proof, however,
requires every `optional-pydantic-*` lock to contain a Pydantic 2 pin, with the existing bounded
governance exception allowed below the base floor.

## Invariants

- Pydantic remains optional until the configured promotion requirements are satisfied.
- The owner package must not list Pydantic in mandatory dependencies.
- The owner package must expose the configured Pydantic extra with the configured Pydantic 2 floor.
- Optional Pydantic generated artifacts must match the root profile set.
- Hosted CI optional Pydantic smoke jobs must cover the same profile set as `pyproject.toml`.
- Typer remains the active framework; Cyclopts migration remains blocked on the declared proof
  gates.
