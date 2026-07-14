## MODIFIED Requirements

### Requirement: Temporal Schedule Identity Uses Canonical Tokens

Temporal schedule maintenance MUST use canonical registry job tokens, canonical invocation triggers,
and the `job_name` workflow-name template without preserving alternate input spellings or removed
template sentinels.

#### Scenario: schedule workflow names render through job_name only

- GIVEN a Temporal schedule uses the managed-job registry
- WHEN workflow names are resolved from a template
- THEN the template MUST interpolate the canonical kebab-case `job_name`
- AND removed alternate placeholders or fixed sentinel templates MUST NOT resolve to alternate
  workflow names

#### Scenario: invocation triggers use canonical tokens

- GIVEN a Temporal schedule or runtime fact records an invocation trigger
- WHEN the trigger context is built
- THEN only `event`, `periodic`, or `manual` are valid trigger tokens
- AND schedule, CLI, or human aliases MUST NOT be treated as canonical trigger input
