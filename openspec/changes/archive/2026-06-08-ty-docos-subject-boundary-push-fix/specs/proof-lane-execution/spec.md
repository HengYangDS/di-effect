# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: DocOS Subject Proof Helpers Narrow Generated Payload Boundaries

DocOS subject-closure proof helpers MUST narrow generated JSON/TOML payload mappings before typed
proof gates consume those mappings.

#### Scenario: subject closure projection satisfies typed proof gates

- GIVEN DocOS subject-closure helpers load generated manifest or fact-ledger payloads
- WHEN they validate that a payload row is mapping-shaped
- THEN they MUST project the row through a concrete typed mapping before `.get(...)` access
- AND optional mapping lookups MUST be held in optional locals until their presence is checked
- AND MCP subject response builders MUST not call mapping methods on values still typed as `object`
