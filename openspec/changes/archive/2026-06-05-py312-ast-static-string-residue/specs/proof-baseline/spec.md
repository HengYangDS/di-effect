## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: inline command static string inspection uses current AST literals

- GIVEN active Python AST inspection resolves static string literals for inline command scans
- WHEN a source file contains literal strings, assigned string variables, or literal join calls
- THEN the helper MUST resolve those values through `ast.Constant`
- AND the active helper MUST NOT retain an `ast.Str` fallback branch
- AND focused tests MUST reject reintroducing the legacy string-node lookup
