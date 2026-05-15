# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agentic Work Uses Transition Coordination Objects

Agentic programming surfaces MUST express work through transition coordination objects rather than
through hidden provider memory, long prompt transcripts, or chat-local state.

#### Scenario: long-running agent batches can be resumed from checkpoint

- GIVEN a long-run checkpoint exists on disk
- WHEN an agent invokes `di-effect repo autonomy longrun --resume-from <checkpoint.json>`
- THEN the command MUST emit the checkpoint summary or JSON without writing a new checkpoint or
  event row
- AND the output MUST expose the active phase, next action, evidence refs, and resume command
- AND the agent MUST be able to continue from that output without reading the full provider chat
  transcript
