# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Agent Handoff Uses Compact Workcell Context

Agentic transition work MUST prefer compact workcell context over full run payloads when continuing
across chats or workers.

#### Scenario: handoff packet fits one transition context

- GIVEN a transition run payload exists
- WHEN an agent needs to continue the task in another context
- THEN the agent SHOULD hand off the workcell projection plus validation evidence
- AND the workcell MUST include enough subject, contract, proof, provider membrane, and side-effect
  semantics to avoid rereading the full run payload unless deeper inspection is needed
