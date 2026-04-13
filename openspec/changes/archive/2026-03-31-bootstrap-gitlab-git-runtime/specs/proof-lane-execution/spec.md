# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted GitLab Proof Lanes Bootstrap Git For Git-Aware Steps

Hosted GitLab proof lanes that run on slim Linux images MUST ensure `git` exists before any
git-aware proof step resolves commit metadata or diffs.

#### Scenario: slim GitLab images install git before git-aware proof steps

- GIVEN the hosted GitLab proof-lane template runs on a Linux image that does not already provide
  `git`
- AND later proof steps resolve commit metadata or changed scopes with git commands
- WHEN the shared GitLab `before_script` bootstraps the job
- THEN it MUST install `git` through the available Linux package manager before those proof steps
  run

#### Scenario: images that already provide git avoid redundant bootstrap

- GIVEN the hosted GitLab proof-lane template runs on a Linux image that already provides `git`
- WHEN the shared GitLab `before_script` bootstraps the job
- THEN it MUST leave the existing `git` binary in place
- AND the proof lane MUST continue without reinstalling the package
