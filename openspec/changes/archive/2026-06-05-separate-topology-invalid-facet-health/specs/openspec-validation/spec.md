## ADDED Requirements

### Requirement: Topology Health Separates Invalid Facet Lifecycle Counts

Repository OpenSpec routing-signal topology health MUST distinguish active invalid facet repair
pressure from archived invalid facet diagnostics while preserving total inventory compatibility.

#### Scenario: topology health publishes lifecycle split counts

- GIVEN routing-signal evidence records invalid facet metadata from active and archived proposals
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN `topology_health.resolution_issue_counts.active_invalid_facet_entries` MUST count active
  invalid facet entries
- AND `topology_health.resolution_issue_counts.archived_invalid_facet_entries` MUST count archived
  invalid facet entries
- AND `topology_health.resolution_issue_counts.invalid_facet_entries` MUST remain the total invalid
  facet entry count

#### Scenario: topology health Markdown labels active invalid facet pressure

- GIVEN routing-signal JSON contains active, archived, and total topology health invalid facet
  counts
- WHEN routing-signal Markdown is rendered
- THEN the topology health section MUST label active invalid facet entries as repair pressure
- AND archived invalid facet entries MUST remain visible as diagnostic inventory
