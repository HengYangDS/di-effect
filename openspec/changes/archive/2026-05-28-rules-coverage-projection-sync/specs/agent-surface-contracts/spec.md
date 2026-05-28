# Delta for Agent Surface Contracts

---

## MODIFIED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that
directs hosts to official lifecycle surfaces, tracked shared skills, and machine-readable manifests
without requiring a vendor-specific wrapper root as repository truth.

#### Scenario: rules coverage projection is generated from RepoOS ontology

- GIVEN `rules/README.md` contains the bounded `repoos:surface-coverage` projection block
- WHEN `di-effect repo ontology generate` runs in a checkout that has the rules root
- THEN the generator MUST refresh that bounded block from the tracked RepoOS ontology coverage rows
- AND it MUST preserve authored rules prose outside that bounded block
- AND `di-effect repo ontology generate --check` MUST report drift when the block no longer matches
  the ontology rows
- AND `di-effect control-plane check guide` MUST validate the same rendered projection rather than a
  separate copy of the coverage rendering logic
