# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor rejects stale research ledger claims for settled residue

- GIVEN the harness map marks a residue row as `accepted` or `closed`
- AND the repository root research ledger has an agent harness row
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the check MUST fail if the research ledger preserves a registered stale "future work" phrase
  for that settled residue
- AND the check MUST NOT infer drift from unrelated `Candidate` research lifecycle status
