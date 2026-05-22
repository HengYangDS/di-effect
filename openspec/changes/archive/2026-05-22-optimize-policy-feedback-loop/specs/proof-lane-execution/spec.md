# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Policy Feedback Loops Front-Load Deterministic Blockers

Policy execution MUST place cheap deterministic drift, evidence, formatting, and import-style checks
before slower proof groups when those checks are selected, without removing downstream required
checks from the run.

#### Scenario: triage group is listed before slower policy groups

- GIVEN `di-effect policy run --profile full-cached --list --json` materializes the selected policy
  graph
- WHEN the graph is rendered for operators or automation
- THEN the first group MUST be `Triage`
- AND downstream required groups MUST remain present in the selected graph

#### Scenario: generated artifact drift fails before slow full-policy families

- GIVEN changed inputs create package metadata, tool-list, documentation registry, DocOS, or quality
  inventory drift
- WHEN `di-effect policy run` selects the corresponding checks
- THEN those drift checks MUST run in the triage group before slower full-policy families
- AND the failure output MUST identify the concrete remediation command or governed check name

#### Scenario: evidence and text-shape blockers are early policy feedback

- GIVEN MCP service evidence, OpenSpec live-spec diff, Markdown format, or import-style checks are
  selected for a policy run
- WHEN the policy graph executes
- THEN those checks MUST run from the triage group before downstream expensive policy families
- AND a failure in those checks MUST be visible without waiting for unrelated slow groups

### Requirement: Full Policy Publication Lanes Share The Cached Full Profile

Protected publication and CI policy lanes MUST invoke full policy through one repository-owned
cached full profile that preserves full-scope semantics.

#### Scenario: strict pre-push uses the shared full cached profile

- GIVEN `.githooks/pre-push` plans its full policy publication gate
- WHEN it builds the policy command
- THEN the command MUST include `di-effect policy run --mode full --profile full-cached`
- AND the command MUST remain part of the protected publication gate before remote mutation

#### Scenario: local full CI uses the shared full cached profile

- GIVEN `di-effect ci pipeline --mode full` builds its policy stage
- WHEN it materializes the policy command
- THEN the command MUST include `--mode full --profile full-cached`
- AND the stage MUST still run the full policy lane rather than a changed-only or fast substitute

#### Scenario: hosted policy templates use the shared full cached profile

- GIVEN GitHub and GitLab CI templates are synchronized
- WHEN the hosted policy jobs are rendered
- THEN each full policy invocation MUST include `--profile full-cached`
- AND generated workflow files MUST match the tracked templates

### Requirement: Policy Profile Environment Sets Are Single-Sourced

Policy profiles MUST compose reusable named environment sets before applying profile-local
overrides, and profile resolution MUST fail closed when a referenced environment set does not exist.

#### Scenario: profile inherits reusable cache environment

- GIVEN a policy profile declares `env_sets = ["policy-cache-enabled"]`
- WHEN the profile runtime resolves its environment
- THEN it MUST include the variables from `policy-cache-enabled`
- AND profile-local environment keys MUST still override inherited keys explicitly

#### Scenario: unknown env set fails closed

- GIVEN a policy profile references an environment set that is not declared in the profile file
- WHEN `di-effect policy run` resolves that profile
- THEN profile resolution MUST fail before executing policy steps
- AND the failure MUST name the unknown environment set

### Requirement: MCP Service Evidence Refreshes Inside Policy Validation

The policy step that validates MCP service evidence MUST refresh required service evidence before
evaluating the evidence contract.

#### Scenario: service evidence check refreshes evidence

- GIVEN the policy graph selects MCP service-evidence validation
- WHEN the service-evidence step executes
- THEN it MUST run the governed service-evidence command with refresh enabled
- AND stale evidence MUST be repaired or reported by that policy step before downstream proof
  families depend on it
