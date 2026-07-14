# Proposal: CI Quality FBT003 Sphinx Mermaid Option

## Why

The strict Ruff advisory lane has a zero budget for `FBT003`. A documentation quality CLI option for
Sphinx Mermaid artifact checks still used a direct `typer.Option(True, ...)` call, reintroducing one
boolean positional value advisory after the strict markdown audit was repaired.

## What Changes

- Replace the direct true-default Typer option with the canonical `true_option` builder.
- Clarify the proof-baseline invariant for documentation quality command surfaces.
- Keep the `FBT003` advisory budget at zero instead of refreshing or relaxing it.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-ruff-fbt003-builder-conformance; reuse=extend;
  change=documentation quality command surfaces must use canonical boolean-option builders for
  true-default Typer options so the strict Ruff advisory `FBT003` budget remains zero;
  facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No CLI option rename or default change.
- No Ruff advisory budget relaxation.
- No new compatibility wrapper.

## Impact

- `di-effect docs check quality sphinx-mermaid-artifacts --require-svg/--allow-no-svg` keeps the
  same behavior while satisfying the strict advisory budget.
