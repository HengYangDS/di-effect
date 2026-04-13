# Delta for proof-lane-execution

______________________________________________________________________

## ADDED Requirements

### Requirement: Fast Governance Artifacts Stay Actionable

The repository MUST require generated workflow and handoff proof artifacts to carry actionable
evidence references and remediation steps before fast governance lanes can treat them as valid
proof.

#### Scenario: agentic workflow summary requires tracked evidence and next steps

- GIVEN `scripts.run.run_agentic_workflow` writes one summary artifact
- WHEN `scripts.checks.check_agentic_workflow_summary_contract` validates that artifact
- THEN the summary MUST include the tracked required-reading set
- AND it MUST include non-empty `evidence_refs` and `next_steps` fields
- AND each referenced evidence file MUST resolve inside the evidence directory

#### Scenario: latest handoff contract requires batch-relative evidence and remediation guidance

- GIVEN `scripts.maintenance.generate_handoff_recovery_contract` writes one contract for the latest
  handoff batch
- WHEN `scripts.checks.check_handoff_recovery_contract` validates that contract
- THEN the contract MUST include non-empty `next_steps`
- AND any listed `evidence_refs` MUST be unique batch-relative file paths
- AND the checker MUST fail when the batch path or an evidence reference does not resolve

#### Scenario: empty handoff state still produces actionable guidance

- GIVEN no handoff batches exist under the tracked handoff root
- WHEN `scripts.maintenance.generate_handoff_recovery_contract` writes the empty-state contract
- THEN the contract MAY emit empty `evidence_refs`
- AND it MUST still emit non-empty `next_steps` that explain how to create the first handoff batch

### Requirement: Fast Governance Lanes Keep Structural Contracts Synchronized

The repository MUST expose dedicated fast-lane checks for structural repo and doc contracts, and it
MUST fail fast when generated governance surfaces drift from their canonical sources.

#### Scenario: changed-only fast policy includes structural governance checks

- GIVEN `python -m scripts.run.run_policy --mode fast --changed-only` touches repo-root or agent
  guidance surfaces
- WHEN the repo-structure proof lane is compiled
- THEN it MUST include dedicated repo-root layout and agent-guide contract checks
- AND those checks MUST run as proof surfaces instead of remaining narrative guidance only

#### Scenario: fast doc checks fail on stale generated registry or auto-block surfaces

- GIVEN changed markdown touches governed docs such as `framework-overview.md` or registry views
- WHEN `python -m scripts.run.run_doc_checks_fast` executes
- THEN it MUST run generated registry-sync and auto-block freshness checks
- AND the lane MUST fail until those generated surfaces are synchronized

#### Scenario: config-layout proof stays stable under Windows-local path constraints

- GIVEN config-layout proof validates SSOT-module allowlist exemptions on Windows
- WHEN the proof materializes temporary local fixtures for those allowed modules
- THEN the fixture strategy MUST avoid path-length false failures
- AND the proof MUST preserve the same allowlist contract instead of weakening policy coverage
