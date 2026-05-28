# Design: Rules Coverage Projection Sync

---

## Decision

Reuse the existing RepoOS ontology generator as the projection owner for the generated surface
coverage block in `rules/README.md`.

The implementation adds a small RepoOS projection helper that:

- renders rows from canonical `surface_roles.toml` coverage data;
- renders the existing Markdown matrix shape governed by `agent_guide_contract.toml`;
- replaces only the bounded `repoos:surface-coverage` block.

The agent guide contract check keeps validating the rendered block, but no longer owns a private
copy of the rendering algorithm.

---

## Reuse Boundary

- `reuse=extend`: extend the existing RepoOS artifact generator and existing guide check.
- No new policy file: `surface_roles.toml` remains the ontology SSOT.
- No new command: `di-effect repo ontology generate` remains the generator surface.
- No new rules engine: `di-effect control-plane check guide` remains the validation surface.

---

## Failure Behavior

- If `rules/README.md` exists but lacks the bounded projection markers, projection generation fails.
- If the rules root is absent in a small test fixture, the projection helper returns no document
  projection.
- If ontology rows change without regenerating the bounded block, `repo ontology generate --check`
  and the guide check both report drift.
