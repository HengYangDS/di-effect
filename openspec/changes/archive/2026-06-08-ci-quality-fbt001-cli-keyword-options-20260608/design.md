# Design: ci-quality-fbt001-cli-keyword-options-20260608

## Decision

Use Python keyword-only separators in Typer command callback signatures to classify CLI options as
keyword-only at the Python boundary.

## Rationale

Typer command callbacks are invoked through Click's keyword argument binding, not through
repository-local positional calls. Boolean option parameters therefore do not need to remain
positional-or-keyword in Python signatures. Adding `*` before the first option parameter removes
safe `FBT001` and `FBT002` findings while preserving Typer's CLI contract.

The migration is limited to decorated Typer callback functions because ordinary functions and public
APIs can have positional callers that require API-specific judgment.

## Validation

- Ruff check and format over governed Python scope.
- Strict Ruff advisory mode with no cache.
- CLI help contract for command-surface parity.
- Focused lint-gate and convergence tests.
- Changed-scope policy before closeout.
