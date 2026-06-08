---
Status: stable
Date: 2026-04-14
---

# Provider Readiness Boundary Productionization Plan

- **Status**: Archived
- **Last Updated**: 2026-03-27
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../README.md)
- **Owner**: Architecture Committee

## Purpose

Define the docs-first execution contract for stage `provider_readiness`: turning provider boundary
design into productionized, testable, and recoverable repository behavior.

---

## Canonical Override

This file is retained for migration execution context. For current target-state policy and adapter
contracts, use:

- [`bp-002-local-first-pluggable-architecture.md`][ref-1]
- [`bp-004-implementation-program-and-residue-erasure.md`][ref-2]
- [`bp-006-tool-capability-contract-openspec.md`][ref-3]

---

## Scope

- Work-tracking provider policy and runtime contract.
- Provider readiness preflight and failure semantics.
- MCP profile and provider compatibility mapping.
- Checkpoint and handoff requirements for provider-state changes.

---

## Deliverables

| Deliverable                  | Description                                         | Owner         | Required |
| ---------------------------- | --------------------------------------------------- | ------------- | -------- |
| Provider Policy Contract     | Canonical provider policy file and validation rules | Architecture  | Yes      |
| Runtime Provider Guardrails  | Provider readiness checks and mismatch blockers     | Engineering   | Yes      |
| Profile Compatibility Matrix | Explicit mapping between provider and MCP profile   | Architecture  | Yes      |
| Provider Preflight Evidence  | Command output and gate result bundle               | QA            | Yes      |
| Checkpoint/Handoff Record    | Recoverable state after provider transition         | PM/Automation | Yes      |

---

## Execution Sequence

1. Freeze provider policy semantics and error taxonomy.
1. Align runtime resolver with policy constraints.
1. Add preflight command for provider readiness and mismatch detection.
1. Bind bootstrap and workflow entrypoints to preflight checks.
1. Capture checkpoint/handoff payload after each provider transition.
1. Validate with unit, policy, and workflow smoke checks.
1. Update OpenSpec change note with evidence references.

---

## Acceptance Gates

| Gate ID | Gate                | Pass Condition                                          |
| ------- | ------------------- | ------------------------------------------------------- |
| PR-G1   | Policy Integrity    | Provider policy checks pass with no drift               |
| PR-G2   | Runtime Enforcement | Invalid provider/profile combinations are blocked       |
| PR-G3   | Workflow Preflight  | Workflow start fails fast on provider unready state     |
| PR-G4   | Recovery Contract   | Checkpoint includes required provider and gate evidence |
| PR-G5   | Docs Consistency    | OpenSpec and SSOT references stay in sync               |

Mandatory command baseline:

Command sources: [`provider.py`][ref-4], [`provider_contract.py`][ref-5],
[`bootstrap_agentic_team_workspace.py`][ref-6], [`run_agentic_workflow.py`][ref-7], and
[`capture_rollout_checkpoint.py`][ref-8].

```powershell
di-effect repo check runtime work-tracking provider-status --provider gitlab --mcp-profile agentic-team --allow-adapter-mode --require-ready
di-effect repo check runtime work-tracking provider-contract
di-effect repo workflow agentic --mcp-profile agentic-team --work-provider gitlab --allow-adapter-work-provider --profile standard --commit-plan --no-commit-execute
di-effect repo workflow agentic --mcp-profile agentic-team --work-provider gitlab --allow-adapter-work-provider --profile standard
di-effect repo governance report weekly --stage provider_readiness --next-action "advance to authority_lock"
```

---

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

---

## Risks and Rollback

- Risk: provider policy drift causes false acceptance.
- Risk: profile/provider mismatch bypass leads to dual-master behavior.

Rollback policy:

1. Stop stage progression immediately on gate failure.
1. Revert stage-local provider changes as one unit.
1. Restore last valid checkpoint and rerun `provider_readiness` gates.

---

## Exit Criteria

`provider_readiness` is complete only when all PR gates pass, checkpoint artifacts are present, and
`authority_lock` start state is recoverable without hidden chat context.

[ref-1]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-2]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-3]: ../../../operations/blueprint/bp-006-tool-capability-contract-openspec.md
[ref-4]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/work_tracking/runtime/cli/provider.py
[ref-5]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py
[ref-6]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/bootstrap.py
[ref-7]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
[ref-8]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/artifacts/cycle.py
