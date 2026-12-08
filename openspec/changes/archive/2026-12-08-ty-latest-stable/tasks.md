# Tasks

## 1. The pin

- [x] 1.1 Set `ty==1.2.0` in the root `check` dependency group and resolve the lock. Verify:
      `uv lock --check` passes and the lock diff moves ty alone, from 0.0.114 to 1.2.0.
- [x] 1.2 Run `uv run --frozen python -m nox -s types` and verify it passes with ty 1.2.0.

## 2. Gates

- [x] 2.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 2.2 Run `uv run --frozen openspec validate ty-latest-stable --strict` and verify it passes.
