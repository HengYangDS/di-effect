# Tasks

## 1. Toolchain

- [x] 1.1 Name the interpreter `{{tools.python.path}}` in the `bootstrap` task of
      `.config/mise/config.toml`, and say in the comment above the interpreter list how a second
      interpreter changes it. Verify: `mise run --dry-run bootstrap` renders the path of Python
      3.14.10.
- [x] 1.2 Add a test to `tests/unit/repository/test_interpreter_matrix.py` that ties the form the
      `bootstrap` task uses to the number of declared interpreters. Verify: it passes, and it fails
      on the form `{{tools.python[0].path}}`.

## 2. Gates

- [ ] 2.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 2.2 Run the official `openspec validate bootstrap-one-interpreter --strict` and verify it
      passes.
