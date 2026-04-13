# Delta for Official Surface Reuse

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Official OpenSpec Surfaces Remain Primary

Repository OpenSpec automation MUST treat the official OpenSpec CLI as the semantic source of truth, while repository-local checks, shared skills, templates, or closeout helpers may add policy validation, compatibility rules, workflow acceleration, or legacy-layout normalization without redefining artifact lifecycle, schema semantics, or folder semantics.

#### Scenario: Official authoring surfaces are used first

- GIVEN a maintainer or agent needs artifact status or authoring instructions for a change
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec status --change <slug> --json`, `openspec instructions <artifact> --change <slug> --json`, `openspec validate`, and `openspec archive`
- AND repo-local templates, shared skills, or guidance MUST extend rather than replace those commands

#### Scenario: Official schema and template surfaces stay primary

- GIVEN a maintainer needs to inspect schema resolution, schema validity, or template materialization for the tracked workflow
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec schema which`, `openspec schema validate`, and `openspec templates --schema di-effect-spec-driven --json`
- AND repo-local schema files and generation guidance MUST remain additive extensions rather than alternate schema authorities

#### Scenario: Repo-local OpenSpec checks stay additive

- GIVEN a repo-local OpenSpec check or archive normalizer runs
- WHEN it evaluates a change or archive folder
- THEN it MUST validate repo-specific policy, compatibility, or legacy cleanup only
- AND it MUST NOT redefine active or archived semantics or invent alternate capability locations

#### Scenario: Archived capability label conflicts with live taxonomy

- GIVEN an archived change contains a capability label not present in `openspec/specs/`
- WHEN taxonomy questions arise during maintenance
- THEN `openspec/specs/` MUST remain the source of truth for the live taxonomy
- AND the archived label is treated as historical evidence only unless the live registry declares an explicit alias

______________________________________________________________________

## REMOVED Requirements

### Requirement: Backend-Neutral Root Activation

- Reason: backend-neutral root activation is a distinct agent-surface ownership concern, not an official-vs-local lifecycle authority concern.
- Migration: use `agent-surface-contracts` for root activation and backend-wrapper boundary requirements.

### Requirement: Tracked Skill Interface Truth Stays Vendor-Neutral

- Reason: neutral skill interface ownership belongs with shared agent-surface contracts rather than official OpenSpec lifecycle authority.
- Migration: use `agent-surface-contracts` for canonical skill interface requirements.
