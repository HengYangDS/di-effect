# Delta for output-governance

---

## ADDED Requirements

### Requirement: Retained Pytest Reports Match Terminal Outcome Counts

Retained pytest public reports MUST use terminal reporter stats as the authoritative public outcome
and collection count source when those stats are available, while preserving the in-memory session
fallback for direct helper use and runtimes that do not provide terminal stats.

#### Scenario: terminal stats override partial in-memory node counts

- GIVEN pytest terminal reporter stats include selected outcome lists and deselected items
- WHEN the retained public pytest report is finalized
- THEN public `collection` counts MUST be derived from the terminal stats
- AND public `outcomes` counts MUST match the terminal-visible outcome totals
- AND the existing in-memory aggregation remains available as a fallback when terminal stats are
  absent
