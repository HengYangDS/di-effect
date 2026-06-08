# Proposal: Live Spec And Example Markdown Format

---

## Why

Broad fast-cached policy reported Markdown format drift in one examples index and two live OpenSpec
specs:

- `examples/index.md`
- `openspec/specs/proof-lane-execution/spec.md`
- `openspec/specs/repo-ontology-governance/spec.md`

The repair is pure repository Markdown formatter output. The live spec files need an archived
OpenSpec rationale in the same diff so agent-harness trigger applicability can account for the
touched governed surfaces.

## What Changes

- Run `di-effect docs format markdown` on the reported files.
- Archive matching capability deltas for the touched live OpenSpec specs.
- Skip spec application during archive because the formatter has already updated the live files and
  no semantic requirement text is being added.

## Non-Goals

- No hand-editing Markdown spacing.
- No new capability rules.
- No formatter bypass or policy relaxation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=proof-lane-live-spec-format-drift-20260608b; reuse=extend;
  change=Broad policy Markdown format failures on the proof-lane live spec are closed through the
  repository formatter; facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local
- `repo-ontology-governance`: subject=repo-ontology-live-spec-format-drift-20260608b; reuse=extend;
  change=Broad policy Markdown format failures on the repo ontology live spec are closed through the
  repository formatter; facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `examples/index.md`
- `openspec/specs/proof-lane-execution/spec.md`
- `openspec/specs/repo-ontology-governance/spec.md`
