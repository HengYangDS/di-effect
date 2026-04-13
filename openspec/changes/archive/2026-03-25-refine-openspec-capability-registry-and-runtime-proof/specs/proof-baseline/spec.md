# Delta for Proof Baseline

______________________________________________________________________

## REMOVED Requirements

### Requirement: Live Workflow Guidance Stays Backend-Neutral

- Reason: backend-neutral workflow guidance is an agent-surface concern, not a proof-threshold concern.
- Migration: use `agent-surface-contracts` for backend-neutral root and workflow guidance ownership.

### Requirement: Skill Interface Contract Stays Backend-Neutral

- Reason: the neutral skill interface contract belongs to the shared agent surface instead of proof baseline.
- Migration: use `agent-surface-contracts` for canonical skill interface ownership.

### Requirement: Multi-Agent Shared State Isolation

- Reason: shared control-plane claim isolation is a coordination-state concern rather than a proof-threshold concern.
- Migration: use `control-plane-coordination` for multi-agent shared-state isolation.
