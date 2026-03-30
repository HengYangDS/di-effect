# Spec

---

## ADDED Requirements

### Requirement: Release Promotion Lanes Enforce Integration Sources

Hosted merge-request and pull-request proof lanes targeting protected release branches MUST accept
only tracked integration branches as promotion sources.

#### Scenario: hosted release promotion accepts dev as the source

- GIVEN hosted CI evaluates a merge or pull request targeting `master`
- AND the source branch is `dev`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST pass
- AND the proof lane MUST preserve the promotion path `dev -> master`

#### Scenario: hosted release promotion rejects task branches

- GIVEN hosted CI evaluates a merge or pull request targeting `master`
- AND the source branch is `task/example-fix`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST fail
- AND the failure MUST direct operators to merge the task branch into `dev` first

#### Scenario: non-release targets remain outside promotion scope

- GIVEN hosted CI evaluates a merge or pull request targeting `dev`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST skip
- AND ordinary task-to-`dev` integration MUST remain allowed
