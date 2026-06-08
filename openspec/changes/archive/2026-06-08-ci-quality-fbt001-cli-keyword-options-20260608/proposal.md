# Proposal: ci-quality-fbt001-cli-keyword-options-20260608

## Summary

Move Typer CLI callback boolean option parameters behind keyword-only separators and tighten the
Ruff advisory budgets for `FBT001` and `FBT002` without changing command-line behavior.

---

## Why

Phase 3 removed `FBT003` by making Typer boolean option defaults explicit at call sites. The
remaining advisory baseline is now dominated by boolean-typed function parameters (`FBT001`) and
boolean default values (`FBT002`). A large safe subset lives in Typer command callbacks, where Click
invokes callbacks by keyword and positional Python call compatibility is not part of the public
contract.

---

## What Changes

- Inventory remaining `FBT001` and `FBT002` findings and isolate Typer command callback signatures.
- Insert keyword-only separators before Typer CLI option parameters where required.
- Keep newly rebased Typer boolean option declarations on the canonical boolean option builders so
  `FBT003` remains zero while callbacks are migrated.
- Absorb rebased documentation-governance Typer commands into the same keyword-only callback
  boolean-option contract.
- Preserve the canonical typed `typer_app_main(app)` module entrypoint shape for newly rebased Typer
  CLI modules.
- Preserve newly rebased terminal agent capsule rows and typed count validation while absorbing
  terminal CLI/runtime drift.
- Keep rebased runtime governance constants synchronized with governed runtime artifact versions
  when closeout gates expose drift.
- Keep the rebased Temporal governance tests within the existing `SLF001` advisory budget by moving
  compose-version fixtures off private module constants.
- Remove stale semantic identifier review retain entries after the rebased data-platform role
  tightening drops the reviewed identifiers.
- Preserve command argument names, option names, defaults, callbacks, help text, and help output.
- Recompute Ruff advisory totals and tighten rule/path-root budgets after migration.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=ruff-advisory-fbt001-fbt002-typer-keyword-options; reuse=extend;
  change=Typer CLI callbacks place boolean option parameters behind keyword-only separators so
  callback signatures stop contributing safe `FBT001` and `FBT002` advisory debt;
  facet:lifecycle=implementation,validation; facet:surface=cli; facet:authority=repo-local

---

## Non-Goals

- Rewriting non-CLI public API signatures that may have positional callers.
- Changing CLI command behavior, option names, defaults, callbacks, or help output.
- Removing or weakening the `FBT001` and `FBT002` advisory selectors.
