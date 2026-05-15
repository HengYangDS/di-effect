# control-plane-coordination Delta

## ADDED Requirements

### Requirement: Sync-State Carries A Bounded Coordination Brief

Machine-first coordination polling MUST include a bounded active hotset so agents can resume from a
small current-state card rather than loading the full board, full carrier, or stale chat history.

#### Scenario: sync-state projects active coordination hotset

- GIVEN awareness contains multiple coordination actions
- WHEN `di-effect control-plane sync-state` builds its payload
- THEN the payload MUST include a `coordination_brief`
- AND that brief MUST cap visible actions to the configured hotset size
- AND it MUST report omitted action count and archive policy for stale or resolved context
