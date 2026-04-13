# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Primary Checkout Remains Canonical Integration Root

The repository primary checkout MUST stay on the canonical integration branch, MUST treat
`integration/dev` as a local proof lane, and MUST separate remote candidate publication from
accepted integration history.

#### Scenario: offline closure lands task work locally

- GIVEN a finished `task/example-fix` branch
- WHEN the operator runs the tracked local integration command
- THEN the repository MUST replay the task commits through `integration/dev`
- AND it MUST fast-forward local `dev` from that proof result
- AND it MAY fast-forward local `master` only from the integrated `dev` result

#### Scenario: online collaboration exports one submit branch from local proof

- GIVEN a finished `task/example-fix` branch
- WHEN the operator prepares one remote review candidate
- THEN the repository MUST replay the task commits through `integration/dev`
- AND it MUST materialize `submit/example-fix` from the proof result
- AND it MUST NOT require publishing `task/example-fix` or `integration/dev` to the remote

#### Scenario: hosted review into integration branch only accepts submit candidates

- GIVEN a hosted merge or pull request targets `dev`
- WHEN the branch-promotion check evaluates the source branch
- THEN the check MUST fail unless the source branch uses `submit/*`
- AND the failure MUST direct the operator to export one review candidate branch first

#### Scenario: pre-push blocks publication of local-only branch roles

- GIVEN a push attempts to publish `task/example-fix` or `integration/dev`
- WHEN the pre-push hook evaluates the ref update
- THEN the hook MUST fail closed
- AND the failure MUST direct the operator to export `submit/example-fix` instead

#### Scenario: pre-push blocks direct publication of accepted branches by default

- GIVEN a push attempts to update protected accepted branches such as `dev` or `master`
- WHEN the pre-push hook evaluates the ref update
- THEN the hook MUST fail closed by default
- AND it MAY allow the push only when an explicit break-glass override is set
