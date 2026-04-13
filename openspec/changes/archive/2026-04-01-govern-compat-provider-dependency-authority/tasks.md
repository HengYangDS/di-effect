# Tasks: Govern compat provider dependency authority

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Confirmed the repository already has one canonical compatibility-authority registry and that raw
  compat-provider dependency ownership should derive from that registry rather than from another
  ad-hoc policy list.
- Added `raw_external_dependencies` metadata to governed compatibility authorities and validated
  single ownership in the policy loader.
- Updated the assembly dependency checker so raw compat-provider dependency violations derive from
  canonical authority ownership instead of the old core-only attrs special case.
- Retired `core_forbidden_external_dependencies` from the tracked assembly dependency contracts.
- Added targeted regression tests for the authority loader and assembly dependency checker.
- Updated the live `layer-direction` and `proof-baseline` specs to describe the authority-derived
  dependency ownership rule.
- Verified the new change with targeted pytest, the direct assembly dependency check, `ruff check`,
  `openspec validate govern-compat-provider-dependency-authority --type change`, and
  `openspec validate --specs`; full `openspec validate --changes` remains blocked by the separate
  active `work-tracking-provider-env-overlay-readiness` change.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the dependency-governance drift is an authority-model problem, not another package-specific special case.
- [x] 0.2 Route the change to `layer-direction` and `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Extend `compat_capability_authority` with raw external dependency ownership metadata.
- [x] 1.2 Derive assembly dependency proof from the authority registry and retire the old core-only rule.
- [x] 1.3 Update targeted tests and live capability specs.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest coverage for the authority policy and assembly dependency proof.
- [x] 2.2 Run the direct assembly dependency check, `ruff check`,
  `openspec validate govern-compat-provider-dependency-authority --type change`, and
  `openspec validate --specs`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after local-first validation passes and the branch is integrated into `dev`.
