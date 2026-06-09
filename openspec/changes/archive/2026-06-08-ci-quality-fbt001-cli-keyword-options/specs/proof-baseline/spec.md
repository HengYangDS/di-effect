# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: Typer callback boolean options use keyword-only signatures

- GIVEN Typer command callbacks declare boolean CLI options
- WHEN a cleanup phase removes safe `FBT001` and `FBT002` debt from those callback signatures
- THEN boolean CLI option parameters MUST be placed behind Python keyword-only separators
- AND boolean option defaults in those callback declarations MUST use canonical boolean option
  builders so `FBT003` remains at zero
- AND migrated Typer CLI modules MUST keep the canonical typed `typer_app_main(app)` entrypoint
  shape
- AND command argument names, option names, defaults, callbacks, help text, and help output MUST
  remain behaviorally equivalent
- AND the strict Ruff advisory budget MUST be recomputed from the resulting diagnostics
- AND non-CLI public API signatures MAY remain in the advisory baseline until an API-specific
  migration proves positional callers are not part of the contract
