## MODIFIED Requirements

### Requirement: Examples Topology Uses Semantic Capability Roots

The repository examples tree MUST expose stable semantic roots that map to governed example subjects
without introducing second owner layers, generated runtime state, or path-shaped categories, and the
topology contract MUST be enforced by executable changed-scope proof.

#### Scenario: cataloged notebooks stay aligned with executable authorities

- GIVEN a maintainer edits a cataloged interactive notebook under `examples/`
- WHEN the notebook is validated by examples catalog governance
- THEN the notebook MUST reference its cataloged executable authority example
- AND notebook source MUST use the canonical public imports and runner idioms for that authority
- AND notebook source MUST NOT retain retired runtime-context imports, noncanonical pipeline step
  imports, stale install troubleshooting, or obsolete sequence-completion labels
- AND the notebook MUST remain output-free and execution-count-free
