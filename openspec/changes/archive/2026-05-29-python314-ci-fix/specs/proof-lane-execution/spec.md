## MODIFIED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted and local Python portability proof lanes MUST remain stable across the active Python support
window.

#### Scenario: doctor command selection accepts structural Typer groups

- GIVEN the active Typer version emits a command group with a `commands` mapping
- AND the object is not a concrete `click.Group` instance
- WHEN doctor command selection resolves the default command or a named child command
- THEN it MUST treat the object as a command group
- AND it MUST preserve the same multiple-command and unknown-command diagnostics
