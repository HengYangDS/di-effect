# Design: Harden decision governance mechanics

---

## Boundary

This change keeps ADR/DEC authority in the existing primary surfaces:

- `docs/_meta/decision_families.toml` remains the family registry source.
- `docs/_meta/decision_record_manifest.json` remains the tracked generated machine projection.
- Decision records remain the semantic authority for ADR/DEC state.

The implementation hardens validation, reporting, and closeout behavior around those surfaces
without adding forwarding layers or private fallback contracts.

## Schema Validation

Decision artifact planning validates source and generated machine payloads against tracked schema
files. The family registry is loaded from TOML and checked against
`resources/schema/docos/decision-family-registry.schema.json`. The manifest is rendered from current
registry and record state, then checked against
`resources/schema/docos/decision-record-manifest.schema.json` before artifact sync can pass. Review
reports for staleness, drift, and spot-check JSON output validate against their tracked report
schemas before writing so policy cannot persist malformed evidence.

The generated manifest now carries the registry-owned family mechanics that make ADR and DEC
equivalent consumers: template root/path, authority surface/boundary, index replacement anchors,
dependency-map replacement anchors, required fields, forbidden fields, and cross-family reference
roles. These fields remain derived from `docs/_meta/decision_families.toml`; the manifest is a
reviewable projection, not a second authority source.

The shared fallback validator is intentionally minimal but now covers the schema constructs used by
these contracts: `const`, `minItems`, and `additionalProperties: false`. Full JSON Schema support
remains the responsibility of optional schema libraries where those are already used.

## Review Evidence

The policy docs slice passes `--report-json` for staleness, drift, and spot-check review commands.
The reports remain under the governed reports tree, so normal artifact policy can protect
persistent evidence without turning it into primary decision source.

## MCP Target Discovery

Repo-local MCP post-create and closeout paths need to know which local client config targets belong
to a checkout even when full MCP payload rendering is unavailable or unnecessary. The projection
module exposes `repo_local_config_paths(...)` as a narrow API that resolves target specs and
deduplicates paths without invoking `render_local_payload`. Synchronization and inspection continue
to own rendering and payload comparison.

## Closeout Scope

Task closeout audit now derives active OpenSpec change count from paths changed by the task branch
relative to its merge-base with the primary branch. This keeps primary-owned active changes from
forcing unrelated task branches into manual review while still flagging branches that modify
multiple active change directories themselves.

## Residue

The backup/residual artifact gate reports git stash entries as residue. Task-worktree retirement
guidance now tells contributors to commit or hand off dirty work instead of using stash as a cleanup
mechanism.
