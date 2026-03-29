# Delta for Governance

---

## MODIFIED Requirements

### Requirement: Capability Taxonomy Governance

The repository OpenSpec taxonomy MUST remain MECE under dynamic change load by routing
each live requirement to exactly one primary sub-capability and exactly one parent
current-truth capability, using primary invariant first and documented split or merge
scorecards for promotion decisions.

#### Scenario: Requirement is routed by primary invariant

- GIVEN a proposed or modified live requirement
- WHEN a contributor classifies that requirement
- THEN they assign it to exactly one primary sub-capability and one parent capability
- AND any cross-capability effects are recorded as secondary impacts rather than duplicate
  live owners

#### Scenario: Capability boundary map records routing and split guidance

- GIVEN a live capability under `openspec/specs/<capability>/`
- WHEN the repository maintains a sibling `design.md` boundary map
- THEN the boundary map MUST describe owned and excluded areas plus the sub-capability
  registry

- AND it MUST record the split or merge scorecard used to decide capability promotion

#### Scenario: New top-level capability is introduced

- GIVEN a contributor proposes a new top-level capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the change MUST include both `specs/<capability>/spec.md` and `design.md`
- AND promotion evidence MUST show an independent invariant, proof surface, and cadence or
  owner

### Requirement: Official OpenSpec Surfaces Remain Primary

Repository OpenSpec automation MUST treat the official OpenSpec CLI and generated local
tool integrations as the semantic source of truth, while repository-local checks may add
policy validation, compatibility rules, or legacy-layout normalization without redefining
artifact lifecycle or folder semantics.

#### Scenario: Official authoring surfaces are used first

- GIVEN a maintainer or agent needs artifact status or authoring instructions for a change
- WHEN they operate the OpenSpec workflow
- THEN they MUST use official surfaces such as `openspec status --change <slug> --json`,
  `openspec instructions <artifact> --change <slug> --json`, `openspec validate`, and
  `openspec archive`

- AND repo templates or guidance extend rather than replace those commands

#### Scenario: Codex integration is refreshed

- GIVEN the repository uses Codex for OpenSpec authoring
- WHEN a maintainer installs or refreshes workflow assets
- THEN they MUST use `openspec init --tools codex` to regenerate the local
  `.codex/skills/openspec-*` bridge

- AND tracked repo-local guidance under `skills/` MUST extend rather than replace the
  official artifact graph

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
