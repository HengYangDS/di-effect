## ADDED Requirements

### Requirement: MCP Subject Closure Tools Are Fact Projections

MCP subject closure tools MUST be projections over generated repository facts and MUST NOT become a
new authority store.

#### Scenario: subject closure tools read DocOS generated facts

- GIVEN `docs/_meta/fact_ledger.json` is present
- WHEN `subject_resolve`, `subject_get`, `authority_chain`, or `proof_closure` is called
- THEN the MCP server MUST read generated fact-ledger subject closures
- AND it MUST return structured JSON rows
- AND missing or ambiguous subjects MUST be reported as structured misses rather than inferred from
  Markdown text
