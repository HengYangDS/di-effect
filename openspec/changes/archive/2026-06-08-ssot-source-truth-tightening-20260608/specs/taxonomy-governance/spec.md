## MODIFIED Requirements

### Requirement: Canonical Subject Owners Stay Singular Across Code And Docs

The repository MUST keep one canonical owner surface per subject across package and documentation
topology, and repeated helpers or repeated explanation surfaces MUST converge or retire before new
owners are introduced.

#### Scenario: SSOT labels name the governed truth subject

- GIVEN active repository docs, metadata, or tests use the SSOT principle
- WHEN they introduce headings, labels, ids, or aliases derived from SSOT
- THEN SSOT MUST continue to mean "Single Source of Truth"
- AND any `SSOT-*` or SSOT-derived label MUST name the concrete truth subject it governs
- AND generic SSOT labels MUST NOT be used as broad authority markers when a more precise owner,
  registry, projection, or evidence name is available

#### Scenario: source-of-truth claims identify one owner surface

- GIVEN active repository prose asserts that a surface is a source of truth, canonical truth, or
  authority for a subject
- WHEN taxonomy governance evaluates the claim
- THEN the prose MUST identify the concrete subject and owner surface or generated projection
- AND the claim MUST NOT imply repo-wide authority outside that named scope
