# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Release Promotion Lanes Enforce Integration Sources

Hosted merge-request and pull-request proof lanes targeting protected release branches MUST accept
only tracked integration branches as promotion sources, MUST normalize provider branch refs before
evaluation, and MUST skip cleanly for targets outside the managed release-promotion scope.

#### Scenario: hosted release promotion accepts dev as the source

- GIVEN hosted CI evaluates a merge or pull request targeting `master`
- AND the source branch is `dev`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST pass
- AND the proof lane MUST preserve the promotion path `dev -> master`

#### Scenario: normalized hosted refs still count as integration branches

- GIVEN hosted CI evaluates a pull request targeting `origin/master`
- AND the source branch is `refs/heads/dev`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST normalize those refs before evaluation
- AND the proof lane MUST still accept the promotion path `dev -> master`

#### Scenario: hosted release promotion rejects task branches

- GIVEN hosted CI evaluates a merge or pull request targeting `master`
- AND the source branch is `task/example-fix`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST fail
- AND the failure MUST direct operators to merge the task branch into `dev` first

#### Scenario: targets outside managed promotion scope remain skipped

- GIVEN hosted CI evaluates a merge or pull request targeting `staging`
- WHEN the branch-promotion policy check runs through `run_policy`
- THEN the check MUST skip
- AND release-promotion enforcement MUST remain limited to the tracked integration and release branches
