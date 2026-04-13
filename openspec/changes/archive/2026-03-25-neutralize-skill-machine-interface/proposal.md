# Proposal: Neutralize Skill Machine Interface

______________________________________________________________________

## Why

The repository already moved shared workflow truth out of `.codex/` and into tracked
`skills/`, but the machine-readable skill contract still uses backend-named files such as
`skills/<skill>/agents/openai.yaml`. That leaves the canonical skill interface biased
toward one host even though the surrounding workflow is now meant to be agent-agnostic.

This matters because the path is not just cosmetic. Schema validation, sidecar checks,
registry entries, generated manifests, and task-sync defaults still treat that backend-
specific filename as repository truth. As long as that contract remains canonical, multi-
backend reuse across Codex, OpenAI, or future hosts is incomplete.

______________________________________________________________________

## What Changes

In scope:

- replace the canonical tracked skill machine interface path with a backend-neutral path under `skills/<skill>/agents/interface.yaml`;
- update skill guidance, DocOS registry/generated inventories, and maintenance scripts to consume the neutral interface path;
- extend existing validation so backend-specific canonical skill interface filenames fail fast instead of drifting back into tracked truth;
- update live OpenSpec specs so agentic behavior, governance truth, and proof obligations all describe the neutral contract.

Out of scope:

- shipping vendor-specific wrapper generators or tracked per-backend adapter files;
- changing local ignored wrapper roots such as optional `.codex/` state outside repository truth;
- broadening this change into general DocOS inventory completeness beyond the files touched by the neutral interface migration.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agentic`: primary invariant=tracked skills must expose one backend-neutral machine interface that any agent backend can consume; via=provider-boundaries; change=define `skills/<skill>/agents/interface.yaml` as the canonical tracked skill interface and keep backend-specific wrappers optional.
- `governance`: primary invariant=repository-owned workflow and skill truth must stay vendor-neutral while official OpenSpec surfaces remain primary; via=official-surface-reuse; change=replace backend-named skill machine docs as canonical tracked truth with a shared neutral interface contract.
- `quality`: primary invariant=repo checks and machine-document inventories must fail when canonical skill interfaces regress to backend-specific filenames or references; via=proof-baseline; change=validate interface paths, sidecars, registry entries, and generated manifests against the neutral contract.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [skills/](../../../../skills)
  - [docs/\_meta/registry.toml](../../../../docs/_meta/registry.toml)
  - [docs/\_meta/catalog.json](../../../../docs/_meta/catalog.json)
  - [docs/\_meta/agent_manifest.json](../../../../docs/_meta/agent_manifest.json)
  - [resources/schema/docos/](../../../../resources/schema/docos)
  - [scripts/checks/](../../../../scripts/checks)
  - [scripts/maintenance/sync_skill_evolution_tasks.py](../../../../scripts/maintenance/sync_skill_evolution_tasks.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/docs/manifest.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/docs/manifest.py)
  - [tests/unit/di_effect_tooling/](../../../../tests/unit/di_effect_tooling)
  - [tests/unit/scripts/](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - tracked skill machine docs will move from `agents/openai.yaml` to `agents/interface.yaml`, so registry and generated inventory outputs must stay synchronized in one change;
  - backend-specific hosts may still keep local wrappers, but they will consume the neutral tracked interface instead of redefining repository truth.
