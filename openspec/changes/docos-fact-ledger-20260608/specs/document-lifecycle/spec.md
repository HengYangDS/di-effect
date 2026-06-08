# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Fact Ledger Projects Registry Truth

DocOS artifact generation MUST provide a generated fact ledger that projects registry-owned document
facts for cleanup and governance review without becoming a second source of truth.

#### Scenario: fact ledger records document facts

- GIVEN `docs/_meta/registry.toml` contains governed document rows
- WHEN DocOS artifact generation runs
- THEN `docs/_meta/fact_ledger.json` MUST include one entry per registry document
- AND each entry MUST include existence and core registry metadata needed for documentation cleanup

#### Scenario: fact ledger records relation candidates

- GIVEN registry document rows declare optional path-like relation metadata
- WHEN the fact ledger is generated
- THEN the ledger MUST expose relation edges with target registration and existence facts
- AND duplicate canonical subject ownership and broken relation targets MAY appear as issue
  candidates

#### Scenario: generated fact ledger remains derived

- GIVEN consumers inspect `docs/_meta/fact_ledger.json`
- WHEN they need authoritative document identity or relation metadata
- THEN they MUST treat `docs/_meta/registry.toml` as the source of truth
- AND the fact ledger MUST be regenerated through DocOS artifact control rather than edited by hand
