## MODIFIED Requirements

### Requirement: Module-Layout Governance Preserves Bootstrap Fidelity And Owner Boundaries

The module-layout governance toolchain MUST treat sanctioned Python bootstrap preambles as governed
setup rather than generic structure debt, MUST keep module-layout-governed Python files owned by
module-layout normalization, and MUST route proof-shared test support modules through a dedicated
support context that enforces public/private section placement.

#### Scenario: tests conftest isolates ambient repo-root authority

- GIVEN hosted or local CI exports `DI_EFFECT_REPO_ROOT` for repository command execution
- WHEN pytest unit tests construct temporary repository roots
- THEN the shared pytest configuration MUST clear ambient `DI_EFFECT_REPO_ROOT` before each test
- AND tests that need a declared repository root MUST set it explicitly within that test
