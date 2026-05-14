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
`resources/schema/docos/decision-record-manifest.schema.json` before artifact sync can pass.

The shared fallback validator is intentionally minimal but now covers the schema constructs used by
these contracts: `const`, `minItems`, and `additionalProperties: false`. Full JSON Schema support
remains the responsibility of optional schema libraries where those are already used.

## Drift Evidence

The policy docs slice passes `--report-json var/reports/governance/decision-drift-radar.json` when
running the decision drift radar. The report remains under the governed reports tree, so normal
artifact policy can protect persistent evidence without turning it into a primary decision source.

## Closeout Scope

Task closeout audit now derives active OpenSpec change count from paths changed by the task branch
relative to its merge-base with the primary branch. This keeps primary-owned active changes from
forcing unrelated task branches into manual review while still flagging branches that modify
multiple active change directories themselves.

## Residue

The backup/residual artifact gate reports git stash entries as residue. Task-worktree retirement
guidance now tells contributors to commit or hand off dirty work instead of using stash as a cleanup
mechanism.
