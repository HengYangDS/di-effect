# Proposal: Decision Record Mechanism Consistency

---

## Why

ADR and DEC governance now share one lifecycle model, but a few author-facing surfaces still taught
slightly different shapes: one README used a four-digit ADR sample, templates placed
`Record Review Date` before semantic decision clocks, and the family-symmetry check did not inspect
template content. These inconsistencies are small in size but high in authority cost because they
teach future authors the wrong transaction shape.

## What Changes

- Canonicalize ADR/DEC sample identifiers to the real three-digit record shape.
- Make ADR/DEC templates teach the same body metadata order as the operating model.
- Make `di-effect docs decision create` emit that order for new records.
- Make `di-effect docs decision update` normalize body metadata order during semantic updates.
- Extend `decision-family-symmetry` so template files, template sample IDs, and template metadata
  order are part of the governed family contract.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-mechanism-consistency; reuse=extend; change=ADR and
  DEC authoring templates, create/update commands, and family-symmetry checks MUST share the same
  three-digit identifier shape and body metadata order; facet:lifecycle=validation,authoring;
  facet:surface=docs,cli; facet:authority=repo-local

## Evidence Plan

- Focused unit tests for decision create, decision update, and decision-family-symmetry.
- ADR/DEC metadata, integrity, version guard, artifacts, code-link, and family-symmetry checks.
- DocOS registry/artifact, quality inventory, OpenSpec, format-selection, BOM, and diff checks.
