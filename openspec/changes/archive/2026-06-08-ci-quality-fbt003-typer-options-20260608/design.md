# Design: ci-quality-fbt003-typer-options-20260608

## Decision

Use canonical `false_option`, `true_option`, `false_option_from`, and `true_option_from` builders
for boolean Typer option declarations.

## Rationale

Typer's `Option` API accepts `default` before `*param_decls`, which makes a direct
`typer.Option(default=False, "--flag")` rewrite invalid Python syntax. `Annotated` is appropriate
for many command callback parameters, but the repository also has shared option constants and
control-plane wiring that receives an injected Typer-compatible module. The builder approach keeps
the boolean default keyword-only at the repository call site, preserves injected-module support, and
keeps all command flag declarations readable.

## Validation

- Ruff check and format over changed Python files.
- Strict Ruff advisory mode with no cache.
- Focused lint-gate policy tests and CLI surface checks.
- Changed-scope policy before closeout.
- `FBT003` advisory budget set to zero.
