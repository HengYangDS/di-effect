# Proposal: OpenSpec Live Spec Markdown Format

---

## Why

Protected branch pre-push full policy reported two live OpenSpec specs as not formatted:

- `openspec/specs/proof-lane-execution/spec.md`
- `openspec/specs/repo-ontology-governance/spec.md`

The repair is pure repository Markdown formatter output: blank-line normalization around the
requirements heading. No live capability semantics change.

## What Changes

- Run `di-effect docs format markdown` on the reported live spec files.
- Archive matching capability deltas so live-spec-diff can account for the touched live specs.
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

- `proof-lane-execution`: subject=proof-lane-live-spec-format-drift; reuse=extend; change=pre-push
  Markdown format failures on the proof-lane live spec are closed through the repository formatter;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local
- `repo-ontology-governance`: subject=repo-ontology-live-spec-format-drift; reuse=extend;
  change=pre-push Markdown format failures on the repo ontology live spec are closed through the
  repository formatter; facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `openspec/specs/proof-lane-execution/spec.md`
- `openspec/specs/repo-ontology-governance/spec.md`
