# Spec Delta: Control Plane Coordination

## Capability: `control-plane-coordination`

---

## ADDED Requirements

### Requirement: Autopilot Maturity and Cross-Worktree Integration

The coordination roadmap MUST include Phases 7-9 for semantic routing, conflict resolution, and self-hosting autopilot. Agent autopilot MUST support unattended cross-worktree integration flows.

#### Scenario: Unattended Semantic Routing

- GIVEN an active multi-agent environment
- WHEN autopilot Phase 7+ is active
- THEN semantic routing MUST prevent file-level overlaps without human intervention
