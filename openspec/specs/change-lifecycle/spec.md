# Change Lifecycle Specification

---

## Purpose

OpenSpec change lifecycle semantics: when a change is required, where active work lives, how tasks stay change-local, and when archive becomes authoritative.

---

## Requirements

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
