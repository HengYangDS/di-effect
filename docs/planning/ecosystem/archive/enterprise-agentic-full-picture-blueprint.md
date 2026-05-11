---
Status: stable
Date: 2026-04-14
---

# Enterprise Agentic Full Picture Blueprint

- **Status**: Archived
- **Last Updated**: 2026-03-31
- **Status Note**: Transitional; see canonical override below.
- **Current Authority**: [BP-002 Local-First Pluggable Architecture][ref-1];
  [BP-004 Implementation Program and Residue Erasure][ref-2];
  [BP-006 Tool Capability Contract OpenSpec][ref-3]
- **Archive Candidate**: Yes. Move to archive when the above authority documents cover all active
  references with runbook and evidence links.
- **Reference map**: [Planning Index](../../README.md)
- **Back**: [Enterprise Cutover Planning](../../cutover/README.md)
- **Owner**: Architecture Committee

## Purpose

Define the complete end-state architecture for enterprise internal human plus multi-agent
collaboration, with OpenSpec as design truth, GitLab-first work control, and Docker-first runtime.

---

## Canonical Override

This document is retained for migration context. When this file conflicts with the local-first
decoupling blueprint, use the blueprint as authority:

- [`docs/operations/blueprint/bp-002-local-first-pluggable-architecture.md`][ref-4]
- `docs/operations/blueprint/bp-004-implementation-program-and-residue-erasure.md` ([source][ref-5])

Historical runtime brand terms in this file are historical planning residue only.

---

## Scope

- Repository-level governance and execution model.
- Tool-role boundaries for OpenSpec, SpecFact, historical adapter surfaces, and provider adapters.
- Non-negotiable policy gates for no-historical, no-dual-master operation.

---

## First-Principles Invariants

- One design truth: OpenSpec ([`openspec/specs/`](../../../../openspec/specs/README.md),
  `openspec/decisions/`, [`openspec/changes/`](../../../../openspec/changes/README.md)).
- One work-control truth: GitLab-first via provider boundary.
- One runtime truth: Docker-first for gate-critical and release-critical flows.
- One recovery truth: explicit checkpoint and handoff artifacts.
- One governance rule: no compatibility residue after cutover acceptance.

---

## Layered Operating Model

| Layer               | Responsibility                               | Primary Artifacts                                                                                                                               | Primary Tools                               | Hard Gate                                       |
| ------------------- | -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- | ----------------------------------------------- |
| Design Governance   | Define intent, constraints, and acceptance   | [`openspec/specs/`](../../../../openspec/specs/README.md), `openspec/decisions/`, [`openspec/changes/`](../../../../openspec/changes/README.md) | OpenSpec                                    | Spec delta required for behavioral code changes |
| Work Control        | Plan, sequence, and track delivery           | GitLab issues/epics/milestones                                                                                                                  | GitLab provider + optional planner adapters | Provider/profile consistency check              |
| Parallel Execution  | Run multiple work packages safely            | Work package manifests, branch/worktree mapping                                                                                                 | Git worktree + scripted orchestration       | No cross-package ownership conflicts            |
| Drift Governance    | Detect code/spec divergence                  | Drift reports and remediation backlog                                                                                                           | SpecFact                                    | Drift threshold policy                          |
| Runtime Governance  | Deterministic execution and release behavior | Docker compose/runtime manifests, gate logs                                                                                                     | Docker, MCP gate pipeline                   | Docker-first gate policy                        |
| Recovery Governance | Cross-dialog continuity and restart safety   | `var/evidence/rollout/checkpoints`, `.../handoffs`                                                                                              | checkpoint tooling + runbooks               | Recovery contract completeness                  |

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
- No retained historical command/path/term after cutover close.

---

## Mandatory Automation Set

- `di-effect repo check runtime work-tracking provider-status --provider <name> [--require-ready]`
- `di-effect repo governance report weekly --stage <stage-id> --next-action "<action>"`
- `di-effect repo workflow agentic --mcp-profile <profile> --work-provider <provider>`
- `di-effect repo workflow agentic --mcp-profile <profile> --work-provider <provider>`

---

## Acceptance Criteria

- A new session can recover current stage, blockers, and next action in under 10 minutes.
- OpenSpec, GitLab-first work items, and evidence links stay bidirectionally traceable.
- Provider mismatch and unready provider states are blocked by preflight policy.
- Docker-first gate path is the only accepted release-critical route.
- Historical sentinel checks report zero unresolved violations.

---

## Exit Condition

This blueprint is complete only when every stage in `06-unattended-execution-full-roadmap.md` is
closed with evidence and no compatibility residue remains.

Execution authority and stream-level closure criteria are defined in
[`enterprise-agentic-master-execution-plan.md`][ref-6].

---

## Archive Candidate Exit Conditions

1. Blueprints `02/03/05` provide complete operator entry and evidence pointers for this topic.
1. No active runbook, policy, or stage checklist links directly to this file as execution authority.
1. At least one migration window has passed with no rollback to this document.

[ref-1]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-2]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-3]: ../../../operations/blueprint/bp-006-tool-capability-contract-openspec.md
[ref-4]: ../../../operations/blueprint/bp-002-local-first-pluggable-architecture.md
[ref-5]: ../../../operations/blueprint/bp-004-implementation-program-and-residue-erasure.md
[ref-6]: enterprise-agentic-master-execution-plan.md
