# control-plane-coordination Delta

## ADDED Requirements

### Requirement: Design-Prep Generated Artifact Resolutions Stay Evidence-Only

Generated documentation and report artifacts from the retained design-prep quarry MUST NOT become
source-of-truth absorption material when current `dev` can regenerate those artifacts from owner
truth.

#### Scenario: generated artifact families are rejected as direct absorption candidates

- GIVEN the retained design-prep terminal ledger contains generated documentation, API reference, or
  report artifact paths
- AND current `dev` has an owner-truth generation flow for those artifacts
- WHEN tracked design-prep resolutions classify those paths
- THEN the generated artifact paths MAY be rejected as direct absorption candidates
- AND the retained quarry MAY remain available as historical evidence for future source-level review

#### Scenario: substantive source material remains queued

- GIVEN the retained design-prep terminal ledger also contains source docs, rules, skills, package
  modules, or tests
- WHEN generated artifact resolutions are applied
- THEN those substantive source paths MUST remain queued unless they have their own explicit
  resolution evidence
