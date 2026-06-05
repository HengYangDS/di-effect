## ADDED Requirements

### Requirement: Facet Issue Inventory Classifies Lifecycle State

Repository OpenSpec routing-signal artifacts MUST classify detailed invalid facet metadata as active
repair pressure or archived diagnostic inventory while preserving the compatibility detail list.

#### Scenario: routing JSON publishes facet issue inventory metadata

- GIVEN routing-signal evidence records invalid facet metadata from active and archived proposals
- WHEN `di-effect repo openspec routing-signals` builds its JSON payload
- THEN the payload MUST include `facet_issue_inventory`
- AND `facet_issue_inventory.active_invalid_facet_entries` MUST count active invalid facet entries
- AND `facet_issue_inventory.archived_invalid_facet_entries` MUST count archived invalid facet
  entries
- AND `facet_issue_inventory.invalid_facet_entries` MUST remain the total invalid facet entry count
- AND `facet_issues` MUST remain the detailed compatibility list

#### Scenario: routing Markdown renders invalid facet metadata inventory

- GIVEN routing-signal JSON contains invalid facet metadata details
- WHEN routing-signal Markdown is rendered
- THEN the detailed invalid facet section MUST identify itself as inventory
- AND each rendered row MUST identify active invalid facet entries as repair pressure or archived
  invalid facet entries as diagnostic inventory
