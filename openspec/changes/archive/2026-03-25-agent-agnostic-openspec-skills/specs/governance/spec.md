# Delta for governance

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Official OpenSpec Surfaces Remain Primary

Repository OpenSpec automation MUST treat the official OpenSpec CLI and tracked shared
workflow skills as the semantic source of truth, while repository-local checks may add
policy validation, compatibility rules, or legacy-layout normalization without redefining
artifact lifecycle or folder semantics.

#### Scenario: Official authoring surfaces are used first

- GIVEN a maintainer or agent needs artifact status or authoring instructions for a change
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec status --change <slug> --json`,
  `openspec instructions <artifact> --change <slug> --json`, `openspec validate`, and
  `openspec archive`
- AND repo templates, tracked skills, or guidance extend rather than replace those commands

#### Scenario: Agent backend integration stays optional

- GIVEN the repository is used from Codex, OpenAI, or another agent backend
- WHEN maintainers inspect the tracked workflow contract
- THEN canonical repository guidance MUST live under `openspec/` and `skills/`
- AND no vendor-specific root directory such as `.codex/` or another backend-named root is required as
  repository source of truth

#### Scenario: Repo-local OpenSpec checks stay additive

- GIVEN a repo-local OpenSpec check or archive normalizer runs
- WHEN it evaluates a change or archive folder
- THEN it MUST validate repo-specific policy, compatibility, or legacy cleanup only
- AND it MUST NOT redefine active or archived semantics or invent alternate capability
  locations

#### Scenario: Archived capability label conflicts with live taxonomy

- GIVEN an archived change contains a capability label not present in `openspec/specs/`
- WHEN taxonomy questions arise during maintenance
- THEN `openspec/specs/` MUST remain the source of truth for the live taxonomy
- AND the archived label is treated as historical evidence only
