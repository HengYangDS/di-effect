# Proposal: Derive OpenSpec Taxonomy Overview

______________________________________________________________________

## Why

The repository already treats live capability `design.md` files as the checked routing
registry for OpenSpec taxonomy decisions, but `openspec/specs/README.md` still hand-maintains
its own capability map. That leaves two tracked descriptions of the same taxonomy surface:
the live boundary docs and a manually edited overview.

Under dynamic change load, that duplication is the weak point. MECE does not hold just
because the rules are written down; it holds only when contributors update one canonical
surface and every other overview is derived from it. The next step is therefore to make
the published taxonomy overview a projection of the live boundary docs instead of a second
hand-authored registry.

______________________________________________________________________

## What Changes

In scope:

- derive the published taxonomy overview in `openspec/specs/README.md` from the live
  capability boundary docs under [openspec/specs/](../../../specs);
- add repo-local sync and validation tooling that renders or checks the overview block by
  reusing the existing OpenSpec taxonomy parsing helpers;
- wire the new overview validation into the existing OpenSpec policy and probe surfaces,
  and update focused workflow guidance or tests accordingly.

Out of scope:

- introducing a second registry file for capabilities or sub-capabilities;
- changing the top-level capability set or adding `active/` or `archive/` under
  `openspec/specs/`;
- replacing official OpenSpec CLI lifecycle commands with repository-local workflow
  semantics.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `governance`: primary invariant=the published taxonomy overview must be derived from live capability ownership instead of hand-maintained duplication; via=taxonomy-governance; change=require repository taxonomy overviews to project live boundary docs rather than acting as a second truth surface
- `quality`: primary invariant=repo-local OpenSpec validation must detect drift between live boundary registries and the published taxonomy overview; via=openspec-validation; change=add sync and gate coverage for the derived taxonomy overview block

If one work item spans multiple independent primary invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [openspec/specs/README.md](../../../specs/README.md)
  - [packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py)
  - [scripts/checks/](../../../../scripts/checks)
  - [scripts/maintenance/](../../../../scripts/maintenance)
  - [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
  - [scripts/run/run_spec_toolchain_probe.py](../../../../scripts/run/run_spec_toolchain_probe.py)
  - [tests/unit/di_effect_tooling/](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - maintainers will stop editing the published taxonomy overview block manually and instead
    update boundary docs first, then regenerate or validate the derived projection;
  - malformed boundary docs will now surface as overview sync failures, which is intentional
    because the boundary docs are already the canonical routing registry.
