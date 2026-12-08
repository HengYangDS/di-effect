# Tasks

## 1. Configuration

- [x] 1.1 Remove `E501` from `lint.ignore` in `.config/checks/ruff/ruff.toml`. Verify: the
      repository's Ruff check over the whole tree reports no finding, and reports `E501` for a
      101-character line.

## 2. Gates

- [x] 2.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 2.2 Run the official `openspec validate ruff-shared-line-length --strict` and verify it passes.
