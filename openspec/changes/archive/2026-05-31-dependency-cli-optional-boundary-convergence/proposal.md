# Proposal: dependency-cli-optional-boundary-convergence

## Why

Pydantic optionality, optional requirements profiles, hosted CI smoke lanes, and the Typer to
Cyclopts migration boundary are already declared in policy, but the proof edges are still too loose:
the lock-floor check proves versions, while separate CI template tests prove scripts by string
presence. That leaves room for future drift where Pydantic stops being an optional owner-package
extra, optional requirement profile artifacts fall out of sync with `pyproject.toml`, or hosted CI
profile smoke jobs cover a different profile set than the generated requirement groups.

The batch closes that gap through existing policy/checker surfaces instead of creating a new
dependency authority. It keeps Typer as the active framework and Cyclopts as a benchmark-required
candidate until the declared migration gates have real evidence.

## What Changes

- Extend the optional dependency policy proof so Pydantic optionality is checked across the owner
  package pyproject, generated optional requirements artifacts, and Pydantic lock files.
- Extend the CI runtime policy proof so hosted GitLab and GitHub optional Pydantic smoke jobs cover
  the same profile set declared in `pyproject.toml`.
- Fix the hosted GitLab default profile gate variable name so the generated pipeline and hosted
  template use the same `ENABLE_PYDANTIC_PROFILES` contract as the job rules.
- Add focused tests for optional owner-package drift, optional artifact/profile drift, and hosted CI
  profile smoke mismatch.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=optional-dependency-runtime-boundary; reuse=extend; change=optional
  Pydantic posture and hosted profile smoke coverage become one machine-checkable runtime boundary.

## Non-Goals

- Promoting Pydantic into the mandatory runtime dependency set.
- Migrating public commands from Typer to Cyclopts before inventory, help, completion, exit-code,
  and benchmark evidence exists.
- Rewriting dependency lock files or upgrading package versions in this batch.
