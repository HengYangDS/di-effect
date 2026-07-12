# Proposal: Repair Runtime Tool Discovery

## Why

The full local closure profile reached the Import Linter gate, but command discovery selected a
stale user-global `lint-imports` wrapper from `PATH`. Its interpreter had been removed by a managed
Python update even though the repository runtime already provided a working Import Linter
executable.

Repository proof must be determined by the locked runtime that executes the command, not by an
unrelated ambient wrapper. This repair also records the required review-trigger handling for a
quality-proof surface.

## What Changes

In scope:

- Prefer an executable colocated with the current interpreter before falling back to ambient `PATH`.
- Add regression coverage for runtime-sibling precedence and ambient fallback.
- Extend the proof-baseline contract and archive the OpenSpec rationale after validation.

Out of scope:

- Installing, upgrading, or removing workstation software or user-global Python packages.
- Changing public command names, Import Linter contracts, or dependency versions.
- Adding compatibility wrappers or exception budgets.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=runtime-tool-executable-precedence; reuse=extend; change=repository
  proof commands prefer the executable colocated with their active interpreter before ambient PATH
  candidates so stale user-global wrappers cannot invalidate locked-runtime verification;
  facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/process/commands/discovery.py`
  - `tests/unit/di_effect_tooling/process/commands/test_discovery.py`
  - `di-effect repo check quality import-linter`

- Interfaces, migrations, or operational risks:

  - Existing commands retain their public shapes; only the execution source becomes deterministic.
  - No workstation mutation occurs; stale ambient wrappers remain outside repository authority.
