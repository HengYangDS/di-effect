## ADDED Requirements

### Requirement: Routing Summary Separates Invalid Facet Lifecycle Counts

Repository OpenSpec routing-signal summary JSON MUST distinguish active invalid facet metadata from
archived invalid facet diagnostics while preserving total inventory compatibility.

#### Scenario: routing summary publishes lifecycle split counts

- GIVEN routing-signal evidence records invalid facet metadata from active and archived proposals
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN `summary.active_invalid_facet_entries` MUST count active invalid facet entries
- AND `summary.archived_invalid_facet_entries` MUST count archived invalid facet entries
- AND `summary.invalid_facet_entries` MUST remain the total invalid facet entry count

#### Scenario: routing summary Markdown labels active repair pressure

- GIVEN routing-signal JSON contains active, archived, and total invalid facet summary counts
- WHEN routing-signal Markdown is rendered
- THEN the header summary MUST label active invalid facet entries separately from archived invalid
  facet entries
- AND the total invalid facet entry count MUST remain visible as inventory rather than active-only
  repair pressure
