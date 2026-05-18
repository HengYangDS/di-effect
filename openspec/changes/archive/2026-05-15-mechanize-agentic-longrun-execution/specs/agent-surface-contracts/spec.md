# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Agentic Work Uses Transition Coordination Objects

Agentic programming surfaces MUST express work through transition coordination objects rather than
through hidden provider memory, long prompt transcripts, or chat-local state.

#### Scenario: long-running agent batches persist bounded checkpoint state

- GIVEN an agent is executing a multi-phase repository task
- WHEN one or more phases complete and the next phase can be planned without human judgment
- THEN the agentic surface MUST persist a compact long-run checkpoint with schema identity, goal,
  phase rows, completed phase count, active phase, evidence refs, next action, and resume command
- AND the checkpoint MUST reference transition workcells, proof evidence, or artifact paths rather
  than embedding full chat transcripts or large logs
- AND the checkpoint MUST let a resuming agent continue without reading the full provider chat
  history

#### Scenario: long-run checkpoint does not imply hidden execution authority

- GIVEN `di-effect repo autonomy longrun` materializes a checkpoint
- WHEN it writes the latest checkpoint and JSONL event row
- THEN it MUST NOT execute proof commands, providers, subprocesses, mutations, rollback, branch
  operations, block mode, or auto mode
- AND any next action it emits MUST be advisory execution context for the acting agent rather than
  an implicit scheduler
