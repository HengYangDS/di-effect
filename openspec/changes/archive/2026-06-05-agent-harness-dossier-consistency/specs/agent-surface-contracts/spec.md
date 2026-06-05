# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor rejects stale dossier claims for closed residue

- GIVEN the harness map marks a residue row as `closed`
- AND the map authority block names an analysis dossier
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN the check MUST fail if the dossier preserves a known stale "future work" phrase for that
  closed residue
- AND the check MUST NOT fail for unrelated open questions that are not registered stale phrases
