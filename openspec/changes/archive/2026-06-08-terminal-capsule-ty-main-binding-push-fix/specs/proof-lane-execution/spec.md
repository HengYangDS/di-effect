# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Typer Main Bindings Remain Canonical For Proof-Owned CLIs

Proof-owned Typer CLI modules MUST bind their public `main` entrypoint through the canonical
entrypoint helper without local wrapper signatures unless the module adds behavior that the helper
does not provide.

#### Scenario: direct Typer app main binding preserves typed argv handling

- GIVEN a proof-owned Typer CLI module exposes a module-level `main`
- AND the module does not need custom entrypoint behavior beyond optional `argv` projection
- WHEN the module binds the entrypoint
- THEN it MUST use the canonical `typer_app_main(app)` callable directly
- AND it MUST NOT wrap the helper with unsupported keyword arguments
- AND broad `ty` validation MUST see an integer-returning entrypoint callable
