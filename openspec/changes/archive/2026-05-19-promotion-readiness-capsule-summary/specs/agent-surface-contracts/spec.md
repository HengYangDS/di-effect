# Delta for agent-surface-contracts

---

## ADDED Requirements

### Requirement: Execution Capsule Summary Lists Promotion Readiness Deep Ref

The global execution capsule summary MUST list promotion-readiness as a deep-context ref whenever
the capsule JSON carries a promotion-readiness command ref.

#### Scenario: summary exposes promotion-readiness continuation ref

- GIVEN `di-effect repo autonomy execution-capsule --output summary` is emitted
- AND the payload includes `deep_context_refs.promotion_readiness_command`
- WHEN an agent reads the compact `deep_refs` line
- THEN that line MUST include `promotion-readiness`
- AND the summary MUST still avoid embedding full readiness gate output
