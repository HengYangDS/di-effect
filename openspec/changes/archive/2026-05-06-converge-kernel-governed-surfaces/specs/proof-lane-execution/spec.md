# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Proof Execution Uses Registered Command-Plane Changed-Scope Gates

Repository-local proof execution MUST run through registered command-plane tools and explicit
changed-scope governance facts. Retired universal-gate command and report IDs MUST NOT be restored
as compatibility facades.

#### Scenario: policy proof execution consumes explicit governance facts

- GIVEN changed-scope governance facts were materialized through the registered command plane
- WHEN policy proof execution runs with a governance-facts manifest
- THEN the selected scope source MUST remain explicit
- AND the selected proof obligations MUST stay attributable to their governing policy contracts
- AND proof execution MUST fail closed when no explicit scope source is available

#### Scenario: retired universal-gate command IDs stay absent

- GIVEN the command-plane registry is the public command authority
- WHEN registry tests inspect governance command IDs
- THEN retired universal-gate command and report IDs MUST be absent
- AND no governance-kernel registry extension MAY be restored as a compatibility surface
