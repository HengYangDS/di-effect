# Proposal: close-openspec-profile-repair-loop

---

## Why

OpenSpec routing signals now expose facet pressure and profile repair candidates, but the
maintenance loop is still implicit. Operators need a stable command that turns candidates into a
bounded review queue, documents the SSOT model, and warns about profile drift without making facet
pressure a hard failure.

---

## What Changes

In scope:

- Add `di-effect repo openspec profile-repair plan` as a read-only maintenance command.
- Generate JSON and Markdown profile-repair plan artifacts from routing-signal evidence.
- Emit warning-only gate signals for active pressure, high-history candidates, and unused facet
  axes.
- Document the OpenSpec SSOT/facet-pressure model and maintenance workflow.
- Register the command in the command-plane catalog and command help surface.

Out of scope:

- Automatically mutating `capability.toml` files.
- Automatically mutating `.config/tooling/repo/openspec_dynamic_facets.toml`.
- Turning facet pressure into a blocking validation gate.
- Publishing any `task/*` branch remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-profile-repair-plan-command; reuse=extend;
  change=repo-local OpenSpec validation must expose a read-only profile repair plan command that
  materializes profile repair candidates into JSON and Markdown maintenance artifacts with
  warning-only gate signals; facet:lifecycle=validation,runtime; facet:surface=cli,schema,docs;
  facet:authority=repo-local; facet:consumer=human,agent
- `taxonomy-governance`: subject=openspec-profile-repair-ssot-runbook; reuse=extend; change=taxonomy
  governance must document the SSOT boundaries and maintenance workflow for capability owners,
  capability profiles, facet registry values, routing evidence, and repair candidates;
  facet:lifecycle=authoring,validation; facet:surface=docs,schema; facet:authority=repo-local;
  facet:consumer=human,agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/profile_repair/plan.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/routing/profile_repair_plan.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/artifact_defaults.py`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `docs/guides/reference/openspec-profile-repair.md`
  - focused unit tests for the planner, CLI, command help, and artifact defaults

- Interfaces, migrations, or operational risks:

  - Adds one command-plane command and additive artifacts under `var/artifacts/openspec/`.
  - The command is read-only except for generated artifact files.
  - Warning-only gates return success unless the underlying routing evidence cannot be built.
