# Design: Retire Policy Alias Residue

______________________________________________________________________

## Context

The repo kernel still contains a small class of transitional policy aliases:

- `layered_defaults_policy.py` mirrors action profile contract constants
- `internal_imports_policy.py` mirrors import boundary contract constants
- `check_layered_defaults.py` delegates directly to `check_action_profile_contracts.py`

These files no longer own behavior or authority. They only keep old names alive, plus a small
amount of alias-only test and lint-baseline residue.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Leave one canonical surface per repo policy concept.
- Remove alias-only modules, entrypoints, and tests.
- Keep the slice narrow and easy to validate.

**Non-Goals:**

- Change canonical policy semantics.
- Rename the canonical policy modules or checks.
- Normalize every historical reference in archived material.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - active change artifacts under `openspec/changes/retire-policy-alias-residue/`
  - `openspec validate --changes`

- Repo-local extensions retained:

  - canonical repo policy modules under `di_effect_tooling.repo`
  - canonical repo check entrypoints under `scripts/checks/`
  - repo-local Ruff baseline cleanup

- Rejected parallel workflow:

  - keep transitional alias names indefinitely beside canonical policy surfaces. This was rejected
    because no in-tree behavior depends on them and they add duplicate vocabulary without adding
    capability.

- Simplest stable owner model:

  - `kernel` already owns repository-core residue erasure and canonical runtime surfaces, so this
    cleanup belongs there instead of being split across multiple policy capabilities.

______________________________________________________________________

## Decisions

- Delete both policy alias modules instead of forwarding forever.
- Delete the layered-defaults alias script instead of preserving a second check command path.
- Delete the alias-only internal-imports test and remove stale baseline rows for already-missing
  layered-defaults tests.
- Keep canonical action-profile and import-boundary policy surfaces unchanged.

______________________________________________________________________

## Risks / Trade-offs

- Risk: an out-of-tree local workflow may still import the alias modules or run the alias script.
  Mitigation: keep the canonical policy modules and canonical check entrypoints unchanged.
- Risk: some stale history may still mention the removed alias names.
  Mitigation: this slice cleans active code and baseline surfaces now; broader history cleanup can be
  handled separately if needed.

______________________________________________________________________

## Migration Plan

- Remove alias modules and alias script.
- Remove alias-only tests and stale baseline rows.
- Validate OpenSpec plus targeted kernel-policy tests.

______________________________________________________________________

## Open Questions

- None for this slice.
