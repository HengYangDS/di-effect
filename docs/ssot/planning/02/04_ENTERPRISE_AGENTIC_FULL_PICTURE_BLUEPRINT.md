# Enterprise Agentic Full Picture Blueprint

- **Status**: Active
- **Last Updated**: 2026-03-10
- **Reference map**: [Planning Index](../README.md)
- **Back**: [Enterprise Cutover Planning](README.md)
- **Owner**: Architecture Committee

---

## Purpose

Define the complete end-state architecture for enterprise internal human plus multi-agent
collaboration, with OpenSpec as design truth, GitLab-first work control, and Docker-first runtime.

---

## Scope

- Repository-level governance and execution model.
- Tool-role boundaries for OpenSpec, SpecKit, SpecFact, SpecKitty, GSD, TaskMaster AI, and
  provider adapters.
- Non-negotiable policy gates for no-legacy, no-dual-master operation.

---

## First-Principles Invariants

- One design truth: OpenSpec (`specs/`, `decisions/`, `changes/`).
- One work-control truth: GitLab-first via provider boundary.
- One runtime truth: Docker-first for gate-critical and release-critical flows.
- One recovery truth: explicit checkpoint and handoff artifacts.
- One governance rule: no compatibility residue after cutover acceptance.

---

## Layered Operating Model

| Layer               | Responsibility                               | Primary Artifacts                                  | Primary Tools                 | Hard Gate                                       |
| ------------------- | -------------------------------------------- | -------------------------------------------------- | ----------------------------- | ----------------------------------------------- |
| Design Governance   | Define intent, constraints, and acceptance   | `specs/`, `decisions/`, `changes/`                 | OpenSpec, SpecKit             | Spec delta required for behavioral code changes |
| Work Control        | Plan, sequence, and track delivery           | GitLab issues/epics/milestones                     | GitLab, TaskMaster AI         | Provider/profile consistency check              |
| Parallel Execution  | Run multiple work packages safely            | Work package manifests, branch/worktree mapping    | SpecKitty                     | No cross-package ownership conflicts            |
| Drift Governance    | Detect code/spec divergence                  | Drift reports and remediation backlog              | SpecFact                      | Drift threshold policy                          |
| Runtime Governance  | Deterministic execution and release behavior | Docker compose/runtime manifests, gate logs        | Docker, MCP gate pipeline     | Docker-first gate policy                        |
| Recovery Governance | Cross-dialog continuity and restart safety   | `var/evidence/rollout/checkpoints`, `.../handoffs` | checkpoint tooling + runbooks | Recovery contract completeness                  |

---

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

---

## Governance Object Identity

| Object     | Identity Field                       | Mandatory |
| ---------- | ------------------------------------ | --------- |
| Spec       | `id` in front matter                 | Yes       |
| Decision   | `id` in front matter                 | Yes       |
| Change     | `id` in front matter                 | Yes       |
| Work Item  | GitLab issue/epic id                 | Yes       |
| Checkpoint | `checkpoint_id`                      | Yes       |
| Evidence   | Stable path under evidence directory | Yes       |

---

## Non-Negotiable Policies

- No hidden design decisions outside OpenSpec.
- No second primary task source besides GitLab-first provider.
- No release path that bypasses Docker-first policy gates.
- No merge of behavior-changing code without spec delta references.
- No retained legacy command/path/term after cutover close.

---

## Mandatory Automation Set

- `python scripts/run/run_work_tracking_provider.py --provider <name> [--require-ready]`
- `python scripts/ops/capture_rollout_checkpoint.py --stage <stage-id> --next-action "<action>"`
- `python scripts/run/run_agentic_workflow.py --mcp-profile <profile> --work-provider <provider>`
- `python scripts/ops/bootstrap_agentic_team_workspace.py --mcp-profile <profile> --work-provider <provider>`

---

## Acceptance Criteria

- A new session can recover current stage, blockers, and next action in under 10 minutes.
- OpenSpec, GitLab-first work items, and evidence links stay bidirectionally traceable.
- Provider mismatch and unready provider states are blocked by preflight policy.
- Docker-first gate path is the only accepted release-critical route.
- Legacy sentinel checks report zero unresolved violations.

---

## Exit Condition

This blueprint is complete only when every stage in
`06_UNATTENDED_EXECUTION_FULL_ROADMAP.md` is closed with evidence and no compatibility residue
remains.

Execution authority and stream-level closure criteria are defined in
`07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md`.
