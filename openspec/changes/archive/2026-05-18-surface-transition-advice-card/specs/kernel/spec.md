# Delta for kernel

---

## ADDED Requirements

### Requirement: Transition Advice Cards Surface Actionable Rows

Transition advice read surfaces MUST resolve local advice artifact refs into bounded actionable
cards without making advice rows authoritative execution plans.

#### Scenario: advice card resolves bounded recommendation rows

- GIVEN a successful local filesystem transition apply run produced one or more advice refs
- WHEN a human or agent requests the transition advice card
- THEN the card MUST include the source advice refs, bounded recommendation rows, evidence anchors,
  replay hints, and unsupported-action posture
- AND the card MUST expose one selected next action derived from the bounded advice rows
- AND the card MUST NOT embed full evidence payloads inline
- AND the card MUST NOT authorize provider execution, provider persistence, mutation, rollback,
  block mode, or auto mode

#### Scenario: advice card fails closed without advice rows

- GIVEN a transition run has no readable advice recommendation rows
- WHEN the advice card is rendered
- THEN the card MUST expose a non-ready status that identifies missing, unreadable, or empty advice
  input
- AND the card MUST NOT invent replay commands or provider actions
