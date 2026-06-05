# Design: terminal-style-governance-fact-membrane

---

## Context

Implementation style pilot rows describe architecture subjects and their proof membranes. They are
not runtime materializers and should not become a second projection of control-plane transport
details.

The governance-fact access checker already blocks raw transport references outside sanctioned
surfaces. The terminal pilot row hit that checker because its `injected_handler_env_refs` field
stored the raw environment variable names rather than the semantic binding roles.

## Decision

- Keep the existing governance-fact access checker boundary unchanged.
- Do not allowlist architecture pilot rows for raw transport literals.
- Express terminal style pilot injections as semantic binding refs:

  - `governance-facts-authority-binding`
  - `governance-facts-manifest-binding`

- Leave canonical transport literals in their existing owner and projection modules.

## Boundary

This change only changes the architecture evidence row. It does not rename environment variables,
change governance-fact manifest loading, or alter changed-scope proof behavior.
