# Delta for Provider Boundaries

______________________________________________________________________

## REMOVED Requirements

### Requirement: Tracked Skill Interfaces Stay Backend-Neutral

- Reason: the neutral skill interface contract belongs to the shared agent surface instead of the provider adapter boundary.
- Migration: use `agent-surface-contracts` for canonical skill interface ownership.
