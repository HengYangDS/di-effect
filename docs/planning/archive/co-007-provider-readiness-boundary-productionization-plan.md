# Provider Readiness Boundary Productionization Plan

- **Status**: Transitional
- **Last Updated**: 2026-03-27
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

## Purpose

Define the docs-first execution contract for stage `provider_readiness`: turning provider boundary
design into productionized, testable, and recoverable repository behavior.

______________________________________________________________________

## Canonical Override

This file is retained for migration execution context. For current target-state policy and adapter
contracts, use:

- [`bp-002-local-first-pluggable-architecture.md`](../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [`bp-004-implementation-program-and-legacy-erasure.md`](../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
- [`bp-006-tool-capability-contract-openspec.md`](../../operations/blueprint/bp-006-tool-capability-contract-openspec.md)

______________________________________________________________________

## Scope

- Work-tracking provider policy and runtime contract.
- Provider readiness preflight and failure semantics.
- MCP profile and provider compatibility mapping.
- Checkpoint and handoff requirements for provider-state changes.

______________________________________________________________________

## Deliverables

| Deliverable                  | Description                                         | Owner         | Required |
| ---------------------------- | --------------------------------------------------- | ------------- | -------- |
| Provider Policy Contract     | Canonical provider policy file and validation rules | Architecture  | Yes      |
| Runtime Provider Guardrails  | Provider readiness checks and mismatch blockers     | Engineering   | Yes      |
| Profile Compatibility Matrix | Explicit mapping between provider and MCP profile   | Architecture  | Yes      |
| Provider Preflight Evidence  | Command output and gate result bundle               | QA            | Yes      |
| Checkpoint/Handoff Record    | Recoverable state after provider transition         | PM/Automation | Yes      |

______________________________________________________________________

## Execution Sequence

1. Freeze provider policy semantics and error taxonomy.
1. Align runtime resolver with policy constraints.
1. Add preflight command for provider readiness and mismatch detection.
1. Bind bootstrap and workflow entrypoints to preflight checks.
1. Capture checkpoint/handoff payload after each provider transition.
1. Validate with unit, policy, and workflow smoke checks.
1. Update OpenSpec change note with evidence references.

______________________________________________________________________

## Acceptance Gates

| Gate ID | Gate                | Pass Condition                                          |
| ------- | ------------------- | ------------------------------------------------------- |
| PR-G1   | Policy Integrity    | Provider policy checks pass with no drift               |
| PR-G2   | Runtime Enforcement | Invalid provider/profile combinations are blocked       |
| PR-G3   | Workflow Preflight  | Workflow start fails fast on provider unready state     |
| PR-G4   | Recovery Contract   | Checkpoint includes required provider and gate evidence |
| PR-G5   | Docs Consistency    | OpenSpec and SSOT references stay in sync               |

Mandatory command baseline:

Command sources:
[`run_work_tracking_provider.py`](../../../scripts/run/run_work_tracking_provider.py),
[`check_work_tracking_provider_contract.py`](../../../scripts/checks/check_work_tracking_provider_contract.py),
[`bootstrap_agentic_team_workspace.py`](../../../scripts/ops/bootstrap_agentic_team_workspace.py),
[`run_agentic_workflow.py`](../../../scripts/run/run_agentic_workflow.py), and
[`capture_rollout_checkpoint.py`](../../../scripts/ops/capture_rollout_checkpoint.py).

```powershell
python scripts/run/run_work_tracking_provider.py --provider gitlab --require-ready
python -m scripts.checks.check_work_tracking_provider_contract
python scripts/ops/bootstrap_agentic_team_workspace.py --mcp-profile agentic-team-gitlab --work-provider gitlab --dry-run
python scripts/run/run_agentic_workflow.py --mcp-profile agentic-team-gitlab --work-provider gitlab --profile standard
python scripts/ops/capture_rollout_checkpoint.py --stage provider_readiness --next-action "advance to authority_lock"
```

______________________________________________________________________

## Evidence Contract

- Policy evidence:

  - provider policy checks
  - policy/config guard outputs

- Runtime evidence:

  - preflight output
  - mismatch failure output

- Recovery evidence:

  - checkpoint id
  - handoff id
  - next-action field

Evidence is invalid if any required field is missing.

______________________________________________________________________

## Risks and Rollback

- Risk: provider policy drift causes false acceptance.
- Risk: profile/provider mismatch bypass leads to dual-master behavior.

Rollback policy:

1. Stop stage progression immediately on gate failure.
1. Revert stage-local provider changes as one unit.
1. Restore last valid checkpoint and rerun `provider_readiness` gates.

______________________________________________________________________

## Exit Criteria

`provider_readiness` is complete only when all PR gates pass, checkpoint artifacts are present, and
`authority_lock` start state is recoverable without hidden chat context.
