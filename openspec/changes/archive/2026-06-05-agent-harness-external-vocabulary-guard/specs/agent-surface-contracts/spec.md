# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor blocks external vocabulary drift in agent authority

- GIVEN the harness map declares external reference models and agent activation authority surfaces
- WHEN `di-effect repo check governance agent-harness` validates those surfaces
- THEN it MUST fail if agent-entrypoint or active-directive authority text contains external
  analogue vocabulary such as `OpenSpec upstream`, `Spec Kit`, or `Superpowers`
- AND it MUST NOT fail for repo-local `OpenSpec` or `MCP` wording
- AND it MUST NOT scan research dossiers or OpenSpec rationale as agent-entrypoint authority
