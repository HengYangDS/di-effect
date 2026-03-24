# Delta for Governance

---

## MODIFIED Requirements

### Requirement: Spec-Driven Change Process

Every change to the system that is more than a one-line correction MUST be captured as an OpenSpec change folder before implementation begins, and accepted current truth MUST remain at `openspec/specs/<capability>/spec.md`.

#### Scenario: New feature proposal

- GIVEN a contributor with a feature idea
- WHEN the contributor runs `/opsx:propose <slug>`
- THEN a change folder is created under `openspec/changes/<slug>/`
- AND the folder contains at minimum `proposal.md`

#### Scenario: Change archival

- GIVEN a change with all tasks completed
- WHEN the contributor runs `/opsx:archive`
- THEN delta specs merge into `openspec/specs/<capability>/spec.md`
- AND the change folder moves to `openspec/changes/archive/<date-slug>/`

#### Scenario: Task status remains change-local until archive

- GIVEN a change folder under `openspec/changes/<slug>/`
- WHEN implementation progresses or completes
- THEN contributors update `tasks.md` checkboxes to reflect actual state
- AND the change remains active until `openspec archive <slug>` or `/opsx:archive` runs
- AND no custom status folders are introduced under `openspec/changes/` or `openspec/specs/`

---

## ADDED Requirements

### Requirement: Capability Taxonomy Governance

The repository OpenSpec taxonomy MUST remain MECE under dynamic change load by assigning each live requirement to exactly one current-truth capability and documenting split or merge triggers for that capability.

#### Scenario: Capability boundary map records split triggers

- GIVEN a live capability under `openspec/specs/<capability>/`
- WHEN the repository maintains a sibling `design.md` boundary map
- THEN the boundary map MUST describe owned and excluded areas
- AND it MUST record the conditions that promote a candidate sub-capability into a new top-level capability

#### Scenario: New top-level capability is introduced

- GIVEN a contributor proposes a new top-level capability
- WHEN the proposal is authored
- THEN the proposal MUST list that capability under `### New Capabilities`
- AND the change MUST include both `specs/<capability>/spec.md` and `design.md`

### Requirement: Official OpenSpec Surfaces Remain Primary

Repository OpenSpec automation MUST reuse official OpenSpec CLI and generated tool integrations as the semantic source of truth.

#### Scenario: Codex integration is refreshed

- GIVEN the repository uses Codex for OpenSpec authoring
- WHEN a maintainer installs or refreshes workflow assets
- THEN they MUST use `openspec init --tools codex` to regenerate the local `.codex/` bridge
- AND tracked repo-local guidance under `skills/` MUST extend rather than replace the official artifact graph

#### Scenario: Archived capability label conflicts with live taxonomy

- GIVEN an archived change contains a capability label not present in `openspec/specs/`
- WHEN taxonomy questions arise during maintenance
- THEN `openspec/specs/` MUST remain the source of truth for the live taxonomy
- AND the archived label is treated as historical evidence only
