# Delta for Official Surface Reuse

______________________________________________________________________

## ADDED Requirements

### Requirement: Backend-Neutral Root Activation

The repository OpenSpec workflow MUST publish one backend-neutral root activation entrypoint that directs hosts to official OpenSpec lifecycle surfaces, tracked shared skills, and existing machine-readable contracts without requiring vendor-specific root directories.

#### Scenario: Root activation points to canonical tracked surfaces

- GIVEN a host or maintainer opens the repository at the root
- WHEN it resolves the tracked OpenSpec workflow entrypoint
- THEN the repository MUST publish a backend-neutral root file such as `AGENTS.md`
- AND that entrypoint MUST point to canonical tracked surfaces under `openspec/`, `skills/`, and existing machine-readable manifests instead of vendor-specific root directories

#### Scenario: Root activation remains additive to official lifecycle semantics

- GIVEN the root activation entrypoint references OpenSpec workflow behavior
- WHEN a maintainer follows those instructions
- THEN the path MUST still anchor on official CLI semantics such as `openspec status`, `openspec instructions`, `openspec validate`, and `openspec archive`
- AND repository-local skills or guidance MUST remain additive rather than redefining lifecycle semantics
