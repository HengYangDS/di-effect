# Delta for proof-baseline

---

## MODIFIED Requirements

### Requirement: Strict Ruff Modernization Respects Python 3.12 Epoch

Strict Ruff modernization MUST enforce Python 3.12-safe improvements without carrying retired
runtime floor parser or annotation compatibility paths in active policy helpers.

#### Scenario: Typer boolean option defaults use canonical builders

- GIVEN direct Typer option declarations need boolean defaults and flag declarations
- WHEN a cleanup phase removes `FBT003` debt from those declarations
- THEN direct `typer.Option(True|False, ...)` and injected `typer_module.Option(True|False, ...)`
  call sites MUST be replaced with canonical boolean-option builders
- AND the builders MUST keep boolean defaults keyword-only from repository call sites
- AND CLI option names, defaults, callbacks, help text, and injected Typer-compatible modules MUST
  remain behaviorally equivalent
- AND the strict Ruff advisory budget MUST set `FBT003` to zero from the resulting diagnostics
