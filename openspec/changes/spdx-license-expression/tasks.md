# Tasks

## 1. The manifests

- [x] 1.1 Declare `license = "Apache-2.0"` in the root `[project]` table and in each of the nine
      `packages/*/pyproject.toml`, replacing the table form, and set each `[build-system]` to
      `requires = ["hatchling>=1.27.0"]`. Verify: `uv lock --check` passes and the lock is
      unchanged.
- [x] 1.2 Add `tests/unit/repository/test_license_declaration.py`, which reads the manifests and
      asserts the expression, the absence of the table form, the build floor, and that `LICENSE` is
      the Apache License 2.0 text. Verify: it passes, and fails on the former manifests.
- [x] 1.3 Build `di-effect-core` with `uv build --package di-effect-core --wheel` and verify its
      metadata names `License-Expression: Apache-2.0`.

## 2. Gates

- [ ] 2.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 2.2 Run `uv run --frozen openspec validate spdx-license-expression --strict` and verify it
      passes.
