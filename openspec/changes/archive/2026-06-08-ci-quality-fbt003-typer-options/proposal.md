# Proposal: ci-quality-fbt003-typer-options-20260608

## Summary

Migrate direct Typer boolean option declarations away from positional boolean defaults, introduce a
canonical boolean-option builder for injected Typer modules, and tighten the Ruff advisory budget so
`FBT003` has a zero-growth budget.

---

## Why

Phase 2 removed safe non-Typer boolean positional call sites, but direct Typer declarations still
used `typer.Option(False, "--flag")` and `typer_module.Option(True, "--flag")` extensively. Typer's
upstream signature places the option default before flag declarations, so direct calls create
review-hostile `FBT003` findings and cannot be repaired with `default=False, "--flag"` syntax.

---

## What Changes

- Add a canonical boolean Typer option builder that keeps boolean defaults keyword-only while
  preserving flag declaration semantics.
- Replace direct `typer.Option(True|False, ...)` and injected `typer_module.Option(True|False, ...)`
  declarations with the canonical builders.
- Preserve command option names, defaults, callbacks, help text, and injected Typer-module support.
- Recompute Ruff advisory totals and tighten the `FBT003` budget to zero after migration.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=ruff-advisory-fbt003-typer-options; reuse=extend; change=Typer boolean
  option declarations use canonical keyword-default builders so positional boolean defaults leave
  the advisory baseline and `FBT003` is budgeted at zero; facet:lifecycle=implementation,validation;
  facet:surface=cli; facet:authority=repo-local

---

## Non-Goals

- Rewriting unrelated boolean parameter definition debt under `FBT001` or `FBT002`.
- Changing CLI command behavior or option names.
