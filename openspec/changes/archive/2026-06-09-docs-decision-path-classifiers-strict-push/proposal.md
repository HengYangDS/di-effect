# Proposal: Docs Decision Path Classifiers Strict Push

## Why

Strict branch publication exposed stale documentation path classifiers left behind by the ADR/DEC
physical layout migration:

- SSOT domain prefixes still treated `docs/adr/` and `docs/dec/` as governed top-level domains.
- Task closeout primary-record detection still recognized only the retired `docs/<family>/...`
  shape.

That made canonical `docs/decisions/dec/accepted/` records invisible to closeout risk classification
and kept the docs SSOT helper out of sync with the accepted physical layout.

## What Changes

- Make docs SSOT domain prefixes use `docs/decisions/adr/` and `docs/decisions/dec/`.
- Make task closeout primary-record detection recognize canonical
  `docs/decisions/<family>/{accepted,archive}/<family>-NNN-*.md` records.
- Preserve existing generated-artifact, implementation-link, governance-doc, and metadata
  classifiers.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=decision-path-classifiers; reuse=extend; change=docs SSOT and task
  closeout decision classifiers must use canonical `docs/decisions/{adr,dec}/` roots instead of
  retired top-level ADR/DEC roots; facet:surface=docs; facet:lifecycle=validation;
  facet:authority=repo-local

## Non-Goals

- No compatibility alias for retired `docs/adr/` or `docs/dec/` roots.
- No change to decision record content, generated artifacts, or closeout command lifecycle.
- No remote publication of task or integration branches.

## Impact

- Strict branch publication can classify canonical ADR/DEC decision surfaces without bypassing
  hooks.
