# Proof Baseline Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Quality Inventory And Advisory Proof Surfaces Reuse Canonical Tooling Runtimes

Quality inventory generation and advisory proof surfaces MUST reuse canonical package-owned tooling
runtimes for external tool catalogs, script coverage, and rendered inventory output.

#### Scenario: external quality governance reuses one canonical catalog

- GIVEN advisory audits, hosted-CI style discovery, and quality inventory generation inspect
  mature external quality tools
- WHEN they need target discovery, advisory planning, or provider metadata
- THEN they MUST reuse one canonical package-owned external quality tool catalog
- AND the repository MUST not keep script-private duplicate catalogs for the same tool set

#### Scenario: quality inventory coverage reuses one canonical script-coverage runtime

- GIVEN `scripts.generate.generate_quality_tool_inventory` regenerates the proof inventory
- WHEN it computes script coverage and rendered Markdown output
- THEN it MUST reuse canonical package-owned coverage and rendering helpers
- AND deleted script-local helper modules MUST not remain as live proof-helper ownership surfaces
