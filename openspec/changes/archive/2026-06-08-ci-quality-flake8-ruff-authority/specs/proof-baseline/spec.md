## ADDED Requirements

### Requirement: Python lint authority is Ruff-owned

Python style-lint proof MUST use Ruff as the active lint runner. Standalone flake8 configuration
surfaces MUST NOT become tracked CI or policy inputs unless a new dated OpenSpec change explicitly
adds a non-Ruff proof requirement.

#### Scenario: standalone flake8 config surfaces stay retired

- GIVEN the repository Python style-lint lane is governed by Ruff
- WHEN config-layout or root-layout policy evaluates tracked repository configuration
- THEN `.config/lint/python` MUST reject standalone flake8 config filenames
- AND root `.flake8` and `setup.cfg` MUST remain outside tracked root entrypoints
- AND Ruff `flake8-*` rule-family configuration MAY remain only under Ruff-owned configuration
  tables
