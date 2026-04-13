# Delta for repo-ontology-governance

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Repo-Wide Meta Plane Stays Separate From Domain Control Planes

The repository MUST place repo-wide ontology and projection inputs under
`.config/tooling/repo/meta/` and MUST keep domain-specific control planes authoritative only for
their own domains.

#### Scenario: principle and vocabulary registries stay repo-meta truth

- GIVEN repository governance needs canonical principle, terminology, or translation metadata for
  non-doc invariants
- WHEN the governance kernel, proof inventory, or derived reporting surfaces resolve that metadata
- THEN they MUST load `.config/tooling/repo/meta/principles.toml` and
  `.config/tooling/repo/meta/vocabulary.toml` as repo-meta truth
- AND downstream docs, reports, schemas, and telemetry MAY project those registries but MUST NOT
  become the canonical owner surface
