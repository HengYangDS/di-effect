# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Terminal Subject Cards Carry Bounded Agent Context

Terminal architecture MUST expose BP-034 subject cards as machine-readable contract records for
bounded human and agent navigation. Each card MUST bind one subject to its kind, rail, owner
package, owner surface, contract refs, allowed root refs, IR-family refs, artifact refs, proof
closure refs, proof command refs, evidence refs, Chronicle refs, forbidden context refs, token
budget note, and support-claim facts.

#### Scenario: terminal subject cards cover BP-034 agentic surfaces

- GIVEN terminal architecture contract records are built
- WHEN subject-card rows are validated
- THEN the row set MUST include package, docs, dataset, feature, model, backtest, service, and
  hot-projection subjects
- AND every row MUST name its subject id, subject kind, rail, owner package, and owner surface
- AND every row MUST include contract refs, allowed root refs, IR-family refs, artifact refs, proof
  closure refs, proof command refs, evidence refs, Chronicle refs, forbidden context refs, token
  budget note, and support claim facts

#### Scenario: shared subject-card record validates reusable navigation facts

- GIVEN terminal architecture, capsules, proof lanes, or semantic graph projections publish subject
  cards
- WHEN a subject-card row is projected or validated
- THEN the row MUST use the shared subject-card contract record
- AND duplicate subject ids, missing required subject ids, missing required subject kinds,
  unsupported rails, unsupported subject kinds, empty owner facts, empty contract refs, empty
  allowed root refs, empty proof refs, empty evidence refs, empty forbidden context refs, or
  unsupported support claim MUST fail validation

#### Scenario: subject cards stay below semantic and runtime authority

- GIVEN a subject card references owner surfaces, proof commands, provider-adjacent roots, or
  capability artifacts
- WHEN a human, agent, capsule, proof lane, or semantic graph projection consumes the card
- THEN the card MAY guide bounded context loading and proof selection
- AND the card MUST NOT scan the repository, execute proofs, generate provider payloads, activate
  target-design frameworks, or become Chronicle truth
- AND subject cards MUST NOT be treated as evidence that the represented subject has migrated to
  terminal implementation style
