# Proof Lane Execution Specification Delta

## ADDED Requirements

### Requirement: Config Layout Proof Is Frontloaded For Config Changes

The repository MUST run config-layout proof before hosted CI becomes the first diagnostic for
tracked `.config/**` layout violations.

#### Scenario: default pre-commit checks config layout

- GIVEN a commit stages tracked files under `.config/`
- WHEN the default fast pre-commit lane selects local hooks
- THEN it MUST run `di-effect repo check config layout`
- AND the hook MUST evaluate the repository-owned config-layout policy rather than a local exception
  list

#### Scenario: changed-scope policy checks config layout

- GIVEN changed-scope policy evaluates a change under `.config/ci/scripts`
- WHEN policy step selection resolves changed flags
- THEN it MUST select `Check config layout`
- AND the step MUST invoke the `repo.check.config.layout` command-plane surface
