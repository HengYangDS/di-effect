# Retire Boolean Positional Call-Site Debt

## Summary

Convert Ruff `FBT003` advisory findings from boolean positional arguments into explicit keyword
arguments, then tighten the Ruff advisory budget to the remaining rule set.

## Why

The strict Ruff advisory lane already reports `FBT003`, but it still carries a zero-slack baseline
for existing call-site debt. Boolean literals at call sites hide the meaning of toggles and make
large command-plane and policy helpers harder to review. This class is narrower than boolean
parameter definition debt because it can often be repaired without changing public signatures.

## What Changes

- Convert safe boolean positional call sites to keyword arguments.
- Preserve public callable signatures; do not make `FBT001` or `FBT002` signature changes in this
  phase.
- Recompute Ruff advisory findings after the call-site cleanup.
- Tighten `.config/tooling/repo/lint_gates.toml` advisory budgets so `FBT003` regressions fail the
  strict advisory lane.
- Update unit expectations for the advisory budget.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=ruff-advisory-fbt003-call-sites; reuse=extend; change=Ruff advisory
  budgets are tightened after explicit boolean call-site cleanup; facet:lifecycle=validation;
  facet:surface=cli; facet:authority=repo-local

## Impact

- `FBT003` advisory debt is removed from or reduced in the strict Ruff advisory baseline.
- Boolean call sites become reviewable without consulting callee signatures.
- Remaining boolean API definition debt stays tracked under `FBT001` and `FBT002` for dedicated
  signature-cleanup phases.
