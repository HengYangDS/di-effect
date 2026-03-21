---
id: DEC-0006-enterprise-agentic-control-plane
status: proposed
owner: architecture-committee
date: 2026-03-08
summary: Adopt GitLab-first work control with an adapter boundary, OpenSpec-first governance, and Docker-first runtime.
supersedes:
superseded_by:
links:
  spec: openspec/specs/active/0007-enterprise-agentic-collaboration-platform.md
  change: openspec/changes/active/2026-03-08-enterprise-agentic-doc-first-cutover-plan.md
ssot_refs:
  - docs/ssot/planning/02/01_ENTERPRISE_AGENTIC_PLATFORM_CUTOVER_PLAYBOOK.md
  - docs/ssot/planning/02/02_CROSS_DIALOG_CONTINUITY_PROTOCOL.md
  - docs/ssot/guides/reference/19_DOCKER_FIRST_RUNTIME_GOVERNANCE_ROADMAP.md
---

# Enterprise Agentic Control Plane

---

## Summary

Use GitLab as the primary work control plane and keep YouTrack optional through a thin provider
adapter. Keep OpenSpec as repo-level design governance and enforce Docker-first runtime execution.

---

## Context

The project has mature governance scripts and multiple integrations, but control-plane ownership is
still diffuse. This increases coordination cost for human + multi-agent execution and weakens
cross-dialog recoverability.

---

## Decision

- GitLab is the default task source of truth for this repository.
- A `WorkProvider` boundary is mandatory to keep IDE/tracker integrations replaceable.
- YouTrack remains supported as an optional provider, not the primary source of truth.
- OpenSpec documents remain mandatory for durable design and change governance.
- Docker-first runtime is mandatory for policy and release-critical workflows.
- After cutover acceptance, no compatibility residue is retained.

---

## Alternatives Considered

- Keep YouTrack as primary control plane.
- Use a proprietary orchestration adapter as primary enterprise task system.
- Run dual-master task control (GitLab + YouTrack in parallel).
- Keep local-first runtime with optional Docker profile.

---

## Consequences

- Collaboration flows become IDE-neutral and provider-pluggable.
- Operational complexity decreases because one task source controls lifecycle state.
- Migration cost is front-loaded due to hard cleanup and strict policy activation.
- External integrations remain possible through adapters without core redesign.

---

## Rollback Plan

- Before hard gate activation, rollback by disabling GitLab-first provider in config and restoring
  the previous provider mapping.
- After hard gate activation, rollback is limited to emergency branch-level bypass with explicit
  architecture approval.

---

## Evidence

- Repository inspection confirms existing policy/check tooling can enforce this model.
- Existing MCP assembly already supports both GitLab-first and YouTrack overlays.
- Current flat change-note growth and mixed control surfaces justify hard source-of-truth
  consolidation.
