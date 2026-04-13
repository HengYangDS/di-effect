# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Compatibility Wrapper Surfaces Preserve Stable Exports

Repo-local compatibility wrappers and legacy module surfaces MUST continue to expose compatibility
names that governed callers and proofs still import after helper ownership narrows behind deeper
modules.

#### Scenario: runtime wrappers keep stable compatibility names after helper refactors

- GIVEN repo-local callers import `scripts.run.run_policy`,
  `di_effect_tooling.mcp.runtime.clients`, or `di_effect_stdlib.logging.core`
- WHEN helper ownership narrows behind lint, config, or typing modules
- THEN those wrapper surfaces MUST continue to expose the compatibility names that governed callers
  and proofs still target
- AND the re-exported names MUST preserve environment override constants and typing fallbacks needed
  by the supported runtime surfaces
