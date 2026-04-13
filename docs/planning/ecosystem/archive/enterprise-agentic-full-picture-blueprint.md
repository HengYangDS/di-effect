# Enterprise Agentic Full Picture Blueprint

- **Status**: Transitional
- **Last Updated**: 2026-03-31
- **Status Note**: Transitional; see canonical override below.
- **Current Authority**: [BP-002 Local-First Pluggable Architecture](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md); [BP-004 Implementation Program and Legacy Erasure](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md); [BP-006 Tool Capability Contract OpenSpec](../../../operations/blueprint/bp-006-tool-capability-contract-openspec.md)
- **Archive Candidate**: Yes. Move to archive when the above authority documents cover all active references with runbook and evidence links.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define the complete end-state architecture for enterprise internal human plus multi-agent
collaboration, with OpenSpec as design truth, GitLab-first work control, and Docker-first runtime.

______________________________________________________________________

## Canonical Override

This document is retained for migration context. When this file conflicts with the local-first decoupling blueprint, use the blueprint as authority:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`](../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md)
- [`docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md`](../../../operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)

Legacy runtime brand terms in this file are historical planning residue only.

______________________________________________________________________

## Scope

- Repository-level governance and execution model.
- Tool-role boundaries for OpenSpec, SpecFact, legacy adapter surfaces, and
  provider adapters.
- Non-negotiable policy gates for no-legacy, no-dual-master operation.

______________________________________________________________________

## First-Principles Invariants

- One design truth: OpenSpec ([`openspec/specs/`](../../../../openspec/specs/README.md), `openspec/decisions/`, [`openspec/changes/`](../../../../openspec/changes/README.md)).
- One work-control truth: GitLab-first via provider boundary.
- One runtime truth: Docker-first for gate-critical and release-critical flows.
- One recovery truth: explicit checkpoint and handoff artifacts.
- One governance rule: no compatibility residue after cutover acceptance.

______________________________________________________________________

## Layered Operating Model

| Layer               | Responsibility                               | Primary Artifacts                                                                                                                               | Primary Tools                               | Hard Gate                                       |
| ------------------- | -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- | ----------------------------------------------- |
| Design Governance   | Define intent, constraints, and acceptance   | [`openspec/specs/`](../../../../openspec/specs/README.md), `openspec/decisions/`, [`openspec/changes/`](../../../../openspec/changes/README.md) | OpenSpec                                    | Spec delta required for behavioral code changes |
| Work Control        | Plan, sequence, and track delivery           | GitLab issues/epics/milestones                                                                                                                  | GitLab provider + optional planner adapters | Provider/profile consistency check              |
| Parallel Execution  | Run multiple work packages safely            | Work package manifests, branch/worktree mapping                                                                                                 | Git worktree + scripted orchestration       | No cross-package ownership conflicts            |
| Drift Governance    | Detect code/spec divergence                  | Drift reports and remediation backlog                                                                                                           | SpecFact                                    | Drift threshold policy                          |
| Runtime Governance  | Deterministic execution and release behavior | Docker compose/runtime manifests, gate logs                                                                                                     | Docker, MCP gate pipeline                   | Docker-first gate policy                        |
| Recovery Governance | Cross-dialog continuity and restart safety   | `var/evidence/rollout/checkpoints`, `.../handoffs`                                                                                              | checkpoint tooling + runbooks               | Recovery contract completeness                  |

______________________________________________________________________

## Unified Lifecycle Contract

1. Capture requirement.
1. Draft OpenSpec proposal/spec delta.
1. Approve decision and scope boundaries.
1. Generate or refine execution tasks in GitLab-first control plane.
1. Create work packages for parallel execution.
1. Execute in Docker-first environment with evidence capture.
1. Run mandatory policy, MCP, test, and docs gates.
1. Capture checkpoint/handoff at session boundaries.
1. Merge accepted changes and archive OpenSpec deltas.
1. Run drift audit and update backlog if divergence exists.

______________________________________________________________________

## Governance Object Identity

| Object     | Identity Field                       | Mandatory |
| ---------- | ------------------------------------ | --------- |
| Spec       | `id` in front matter                 | Yes       |
| Decision   | `id` in front matter                 | Yes       |
| Change     | `id` in front matter                 | Yes       |
| Work Item  | GitLab issue/epic id                 | Yes       |
| Checkpoint | `checkpoint_id`                      | Yes       |
| Evidence   | Stable path under evidence directory | Yes       |

______________________________________________________________________

## Non-Negotiable Policies

- No hidden design decisions outside OpenSpec.
- No second primary task source besides GitLab-first provider.
- No release path that bypasses Docker-first policy gates.
- No merge of behavior-changing code without spec delta references.
- No retained legacy command/path/term after cutover close.

______________________________________________________________________

## Mandatory Automation Set

- `python scripts/run/run_work_tracking_provider.py --provider <name> [--require-ready]`
- `python scripts/ops/capture_rollout_checkpoint.py --stage <stage-id> --next-action "<action>"`
- `python scripts/run/run_agentic_workflow.py --mcp-profile <profile> --work-provider <provider>`
- `python scripts/ops/bootstrap_agentic_team_workspace.py --mcp-profile <profile> --work-provider <provider>`

______________________________________________________________________

## Acceptance Criteria

- A new session can recover current stage, blockers, and next action in under 10 minutes.
- OpenSpec, GitLab-first work items, and evidence links stay bidirectionally traceable.
- Provider mismatch and unready provider states are blocked by preflight policy.
- Docker-first gate path is the only accepted release-critical route.
- Legacy sentinel checks report zero unresolved violations.

______________________________________________________________________

## Exit Condition

This blueprint is complete only when every stage in
`06-unattended-execution-full-roadmap.md` is closed with evidence and no compatibility residue
remains.

Execution authority and stream-level closure criteria are defined in
[`enterprise-agentic-master-execution-plan.md`](enterprise-agentic-master-execution-plan.md).

______________________________________________________________________

## Archive Candidate Exit Conditions

1. Blueprints `02/03/05` provide complete operator entry and evidence pointers for this topic.
1. No active runbook, policy, or stage checklist links directly to this file as execution authority.
1. At least one migration window has passed with no rollback to this document.
