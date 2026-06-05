# Spec

---

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Have A Read-Only Doctor

Repository governance checks MUST expose a read-only agent harness surface-map doctor that validates
the machine-readable harness map without creating a new harness authority.

#### Scenario: doctor validates harness evidence ref fragments

- GIVEN the harness map declares `covered_by` refs, `proof_refs`, or residue proof refs
- WHEN a ref points at a repository Markdown artifact with a `#anchor`
- THEN the agent harness doctor MUST require that anchor to resolve to a heading in that artifact
- AND refs that point at `docs/_meta/agent_harness_surface_map.json#field` MUST resolve `field` to a
  top-level field in the harness map
- AND refs with fragments MUST NOT point at other non-Markdown artifacts
