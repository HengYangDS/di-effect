# Delta for agent-surface-contracts

---

## ADDED Requirements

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
  style pilots, and hot-path proof packs
- AND count drift between the capsule and projected rows MUST fail validation

#### Scenario: capsule stays token-bounded for agents

- GIVEN an agent consumes the terminal agent capsule
- WHEN it selects context for terminal architecture, framework membrane, style migration, data
  platform, or hot-path work
- THEN it MAY use owner surfaces, allowed roots, proof commands, role membrane ids, deletion tests,
  style pilot refs, and proof-pack carrier decisions to choose bounded context
- AND it MUST NOT treat the capsule as a provider registry, repository scanner, generated provider
  payload, Chronicle fact, or current-support claim
- AND it MUST NOT require loading benchmark logs, row samples, array chunks, provider session state,
  or full terminal blueprints before selecting the first context slice
