# Proposal: Residue Boundary Retired Support Marker Repair

---

## Why

The final broad policy pass found active blueprint and framework-admission surfaces still carrying
retired runtime and validation-framework support markers. Those strings are no longer live guidance;
they are residue under the active Python 3.12+ epoch and must be removed from active docs and
production code.

This change keeps the existing residue-boundary policy intact and repairs the active surfaces that
violated it.

## What Changes

In scope:

- Replace active blueprint wording that names retired support lines with current epoch and
  major-line posture language.
- Refactor framework admission code so it still rejects older pydantic major-line inputs without
  preserving concrete retired marker literals in production source.
- Run residue-boundary and focused unit validation before closeout.

Out of scope:

- No dependency floor, optional-group, or runtime support expansion.
- No new residue-boundary marker family.
- No rewrite of historical archive or release-history evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=residue-boundary-retired-support-markers; reuse=extend; change=active
  blueprint and framework admission surfaces close retired runtime and pydantic support marker
  residue under the existing residue-boundary proof; facet:lifecycle=validation;
  facet:surface=docs,schema; facet:authority=repo-local

## Impact

- `docs/operations/blueprint/bp-037-framework-dependency-retirement-selection.md`
- Path:

  ```text
  packages/di-effect-contracts/src/di_effect_contracts/repo/providers/dependency_config_authority/frameworks.py
  ```

- Existing dependency-config authority unit tests.
