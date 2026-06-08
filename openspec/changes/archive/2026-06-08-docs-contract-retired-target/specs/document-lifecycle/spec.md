## ADDED Requirements

### Requirement: Docs Root Entry Contract Stays Kernel-First

The docs root README MUST expose the entry section declared by the root guidance contract.

#### Scenario: docs root README exposes kernel-first entry heading

- GIVEN `docs/_meta/contracts.toml` declares the `docs-root-readme-structure` contract
- WHEN the root guidance document contract test evaluates `docs/README.md`
- THEN `docs/README.md` MUST expose `Kernel-First Entry`
- AND the document MUST NOT rely on the retired `Start Here` heading to satisfy that entry role
