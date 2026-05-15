# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Sync-State Carries A Bounded Coordination Brief

Machine-first coordination polling MUST include a bounded active hotset so agents can resume from a
small current-state card rather than loading the full board, full carrier, or stale chat history.
The hotset MUST prioritize escalated, reclaimable, claimed, and actionable coordination items before
lower-signal observations and MUST project a concrete `attention.next_action` value when attention
is required.

#### Scenario: sync-state projects active coordination hotset

- GIVEN awareness contains multiple coordination actions
- WHEN `di-effect control-plane sync-state` builds its payload
- THEN the payload MUST include a `coordination_brief`
- AND that brief MUST cap visible actions to the configured hotset size
- AND it MUST report omitted action count and archive policy for stale or resolved context

#### Scenario: hotset attention points at the highest-risk action

- GIVEN the coordination brief contains escalated or reclaimable active actions
- WHEN `di-effect control-plane sync-state --json-lines` renders the payload
- THEN the visible action list MUST rank escalated blocking actions before lower-signal actions
- AND `coordination_brief.attention.state` MUST report that attention is required
- AND `coordination_brief.attention.next_action` MUST describe the first ranked action category to
  resolve
