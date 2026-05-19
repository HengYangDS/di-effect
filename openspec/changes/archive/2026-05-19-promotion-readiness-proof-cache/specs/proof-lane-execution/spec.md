# proof-lane-execution Spec Delta

## MODIFIED Requirements

### Requirement: Promotion Readiness Uses Allowed Observation Boundaries

Promotion-readiness checks MUST gather git workspace facts and host-environment readiness through
allowed process or command-plane observation boundaries rather than direct imports from disallowed
module scopes. When strict readiness checks run, the gate graph MUST include generated-artifact,
OpenSpec, whitespace, changed-test, changed-scope Markdown format, and module-dependency contract
preflight checks so common strict-push repair loops are exposed before publication. When operators
explicitly request proof recording, the command MUST persist only a bounded latest evidence artifact
for the evaluated promotion state.

#### Scenario: promotion readiness avoids direct git and host-env module edges

- GIVEN `di-effect repo autonomy promotion-readiness` builds its readiness payload
- WHEN it observes branch, dirty state, upstream, or host-env readiness
- THEN it MUST use allowed process or command-plane boundaries for those observations
- AND `repo.autonomy` MUST NOT import disallowed git or host-env runtime modules for that payload
- AND the payload MUST remain read-only and fail-closed when those observations fail

#### Scenario: auxiliary env-doctor drift does not block ready host env

- GIVEN the host environment doctor emits canonical key-value fields with `status=ready`,
  `command_status=ready`, `requirements_status=ready`, and a Python path
- AND the doctor exits non-zero because of auxiliary local IDE or MCP drift outside the host env
- WHEN promotion readiness interprets host-environment readiness
- THEN it MUST treat the host env as ready for read-only gate execution
- AND it MUST retain the auxiliary drift as an issue without adding `host-env-not-ready`

#### Scenario: promotion readiness includes late strict-push repair gates

- GIVEN `di-effect repo autonomy promotion-readiness --run-checks --strict` runs
- AND changed Markdown targets exist in the promotion scope
- WHEN it builds the strict preflight gate graph
- THEN the graph MUST include a changed-scope Markdown format gate
- AND the graph MUST include a module-dependency contract gate
- AND failed rows MUST include remediation commands operators can run before strict push

#### Scenario: explicit promotion-readiness proof recording is bounded

- GIVEN `di-effect repo autonomy promotion-readiness --run-checks --record-proof` runs
- WHEN the command finishes its readiness payload
- THEN it MUST write one bounded latest proof artifact under the autonomy artifact namespace
- AND the artifact MUST include schema, stage, root, primary root, promotion root, workspace head,
  dirty state, verdict, blocker ids, required actions, evidence refs, and compact gate rows
- AND it MUST NOT record full command transcripts or run provider, mutation, rollback, or branch
  operations

#### Scenario: proof recording requires explicit checks

- GIVEN `di-effect repo autonomy promotion-readiness --record-proof` runs without `--run-checks`
- WHEN the command builds its payload
- THEN it MUST NOT write a proof artifact
- AND the payload MUST remain fail-closed with an explicit proof-recording skip reason
