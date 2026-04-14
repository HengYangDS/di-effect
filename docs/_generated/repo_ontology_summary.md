---
Status: stable
Date: 2026-04-14
---

# Repo Ontology Summary

- Meta root: `.config/tooling/repo/meta`
- Asset kinds: 13
- Relation types: 9
- Surface roles: 16
- Projection contracts: 4
- Authority contracts: 4

---

## Source Files

- `asset_kinds`: `.config/tooling/repo/meta/asset_kinds.toml`
- `relation_types`: `.config/tooling/repo/meta/relation_types.toml`
- `surface_roles`: `.config/tooling/repo/meta/surface_roles.toml`
- `projection_contracts`: `.config/tooling/repo/meta/projection_contracts.toml`
- `authority_contracts`: `.config/tooling/repo/meta/authority_contracts.toml`

---

## Plane Coverage

| Plane         | Asset Kinds                                                                                      | Surfaces                                                                   |
| ------------- | ------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------- |
| `truth`       | `Capability`, `Decision`                                                                         | `openspec/specs`, `docs/adr/accepted`, `docs/dec/accepted`                 |
| `rule`        | `Policy`, `StableEntrypoint`                                                                     | `.config/tooling/repo`, `.config/tooling/repo/meta`, `docs/_meta`, `rules` |
| `realization` | `Assembly`, `Module`, `Narrative`, `Action`, `EnvironmentShell`, `ResourcePack`, `GeneratedView` | `packages`, `docs`, `skills`, `examples`, `scripts`, `tools`, `resources`  |
| `proof`       | `ProofSet`                                                                                       | `tests`                                                                    |
| `state`       | `StateStream`                                                                                    | `var`                                                                      |

---

## Asset Kinds

| Kind               | Prefix  | Plane         | Authority   | Canonical Roots                                   |
| ------------------ | ------- | ------------- | ----------- | ------------------------------------------------- |
| `Capability`       | `cap`   | `truth`       | `canonical` | `openspec/specs`                                  |
| `Decision`         | `dec`   | `truth`       | `canonical` | `docs/adr/accepted`, `docs/dec/accepted`          |
| `Policy`           | `pol`   | `rule`        | `canonical` | `.config/tooling/repo`, `rules`                   |
| `Assembly`         | `pkg`   | `realization` | `canonical` | `packages`                                        |
| `Module`           | `mod`   | `realization` | `canonical` | `packages`                                        |
| `ProofSet`         | `prf`   | `proof`       | `canonical` | `tests`                                           |
| `Narrative`        | `nar`   | `realization` | `canonical` | `docs`, `examples`, `skills`                      |
| `Action`           | `act`   | `realization` | `canonical` | `scripts`                                         |
| `EnvironmentShell` | `sh`    | `realization` | `canonical` | `tools`                                           |
| `ResourcePack`     | `res`   | `realization` | `canonical` | `resources`                                       |
| `StableEntrypoint` | `entry` | `rule`        | `canonical` | `rules`, `docs/_meta`                             |
| `GeneratedView`    | `view`  | `realization` | `derived`   | `docs/_generated`, `var/artifacts`, `var/reports` |
| `StateStream`      | `st`    | `state`       | `canonical` | `var`                                             |

---

## Surface Roles

| Path                        | Plane         | Role                      | Primary Asset Kind |
| --------------------------- | ------------- | ------------------------- | ------------------ |
| `openspec/specs`            | `truth`       | `capability_truth`        | `Capability`       |
| `docs/adr/accepted`         | `truth`       | `decision_truth`          | `Decision`         |
| `docs/dec/accepted`         | `truth`       | `decision_truth`          | `Decision`         |
| `.config/tooling/repo`      | `rule`        | `repo_policy_contracts`   | `Policy`           |
| `.config/tooling/repo/meta` | `rule`        | `repo_meta_control`       | `Policy`           |
| `docs/_meta`                | `rule`        | `docs_domain_control`     | `Policy`           |
| `rules`                     | `rule`        | `operational_entrypoints` | `StableEntrypoint` |
| `packages`                  | `realization` | `assemblies`              | `Assembly`         |
| `docs`                      | `realization` | `narrative_projection`    | `Narrative`        |
| `skills`                    | `realization` | `capability_projection`   | `Narrative`        |
| `examples`                  | `realization` | `reference_narratives`    | `Narrative`        |
| `scripts`                   | `realization` | `actions`                 | `Action`           |
| `tools`                     | `realization` | `environment_shells`      | `EnvironmentShell` |
| `resources`                 | `realization` | `resource_packs`          | `ResourcePack`     |
| `tests`                     | `proof`       | `proof_sets`              | `ProofSet`         |
| `var`                       | `state`       | `runtime_state`           | `StateStream`      |

---

## Projection Contracts

| Projection            | Authority | Inputs                                                                                                                                                                                                                                                                                        | Outputs                                                                                                    |
| --------------------- | --------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `docos`               | `derived` | `docs/_meta` (rule), `docs` (truth), `rules` (rule), `skills` (realization), `openspec` (truth), `packages/**/README.md` (realization), `tools/**/README.md` (realization), `examples/**/README.md` (realization)                                                                             | `docs/_meta/catalog.json` (rule), `docs/_meta/agent_manifest.json` (rule), `docs/_generated` (realization) |
| `architecture_views`  | `derived` | `.config/tooling/repo/meta` (rule), `openspec/specs` (truth), `docs/adr/accepted` (truth), `docs/dec/accepted` (truth)                                                                                                                                                                        | `tools/likec4/models` (realization), `docs/_generated` (realization)                                       |
| `repo_reports`        | `derived` | `.config/tooling/repo/meta` (rule), `tests` (proof), `scripts` (realization), `tools` (realization), `var/evidence` (state)                                                                                                                                                                   | `docs/_generated` (realization), `var/reports` (state), `var/evidence` (state)                             |
| `repo_ontology_views` | `derived` | `.config/tooling/repo/meta/asset_kinds.toml` (rule), `.config/tooling/repo/meta/relation_types.toml` (rule), `.config/tooling/repo/meta/surface_roles.toml` (rule), `.config/tooling/repo/meta/projection_contracts.toml` (rule), `.config/tooling/repo/meta/authority_contracts.toml` (rule) | `docs/_generated/repo_ontology_summary.md` (realization), `var/artifacts/repo/repo_ontology.json` (state)  |

---

## Authority Contracts

| Authority                       | Owner Path                                                     | Realization Paths                                              | Derived Paths                                                                                                               | Exception Policy        |
| ------------------------------- | -------------------------------------------------------------- | -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- | ----------------------- |
| `repo_meta.principles`          | `.config/tooling/repo/meta/principles.toml` (rule)             | n/a                                                            | n/a                                                                                                                         | `central_registry_only` |
| `repo_meta.vocabulary`          | `.config/tooling/repo/meta/vocabulary.toml` (rule)             | n/a                                                            | n/a                                                                                                                         | `central_registry_only` |
| `repo_meta.authority_contracts` | `.config/tooling/repo/meta/authority_contracts.toml` (rule)    | n/a                                                            | `docs/_generated/repo_ontology_summary.md` (realization), `var/artifacts/repo/repo_ontology.json` (state)                   | `central_registry_only` |
| `compat.capability_authority`   | `.config/tooling/repo/compat_capability_authority.toml` (rule) | `packages/di-effect-compat/src/di_effect_compat` (realization) | `scripts/checks/check_compat_imports.py` (realization), `scripts/checks/check_compat_capability_authority.py` (realization) | `central_registry_only` |

---

## Relation Types

| Relation      | Description                                                    |
| ------------- | -------------------------------------------------------------- |
| `defines`     | Source declares stable semantics or contract for target.       |
| `constrains`  | Source limits or shapes target behavior.                       |
| `realizes`    | Source materially implements or expresses target.              |
| `proves`      | Source demonstrates that target satisfies a contract.          |
| `projects_to` | Source emits a rebuildable derived view.                       |
| `runs_in`     | Source executes inside a runtime or environment shell.         |
| `stabilizes`  | Source protects a consumer-facing path or invocation contract. |
| `emits`       | Source produces runtime state, evidence, or reports.           |
| `supersedes`  | Source replaces older truth or policy.                         |
