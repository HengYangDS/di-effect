# Delta for agent-surface-contracts

---

## MODIFIED Requirements

### Requirement: Terminal Agent Capsule Projects Bounded Contract Context

The terminal architecture MUST expose a bounded agent capsule projection over the existing terminal
architecture contract. The capsule MUST preserve terminal flow, support-claim boundaries, subject
cards, IR family summaries, framework role membranes, first style pilots, and native hot-path
proof-pack summaries without becoming a new semantic authority.

#### Scenario: capsule validates against terminal contract rows

- GIVEN terminal architecture contract records are built
- WHEN the terminal agent capsule is projected and validated
- THEN the capsule MUST declare a terminal-agent-capsule schema version, capsule id, contract id,
  target-agent support claim, and target-contract support claim
- AND the capsule MUST preserve the terminal public flow and implementation flow
- AND the capsule MUST include synchronized counts for subject cards, IR families, role membranes,
  style pilots, data-platform roles, and hot-path proof packs
- AND capsule count validation MUST use a typed mapping lookup that remains valid under static type
  gates
- AND count drift between the capsule and projected rows MUST fail validation
