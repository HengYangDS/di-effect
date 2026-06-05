# Proposal: active-doc-retired-spec-key-removal

## Summary

Remove active-doc OpenSpec metadata compatibility for the retired singular `links.spec` key and make
active document governance reject that shape explicitly.

## Problem

Active governed documents now use canonical `links` list entries or `links.specs` collections for
OpenSpec capability links. The active-doc link runtime still accepted the retired singular
`links.spec` frontmatter key and tests still proved that compatibility path.

That kept an old metadata surface alive even though active documents no longer use it.

## Scope

- Stop treating `links.spec` as a valid OpenSpec metadata link source.
- Fail active-doc governance when active frontmatter declares `links.spec`.
- Extend residue-boundary coverage for retired active-doc `links.spec` rows.
- Update focused active-doc link and residue-boundary tests.
- Update document-lifecycle and proof-baseline authority.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=active-doc-openspec-links; reuse=tighten; change=reject retired
  singular `links.spec` metadata keys.
- `proof-baseline`: subject=active-doc-links-spec-residue; reuse=extend; change=active
  residue-boundary rejects retired `links.spec` rows in active documents.

## Non-Goals

- Changing canonical `links` list or `links.specs` metadata support.
- Rewriting archived historical decision records.
- Changing body prose OpenSpec link validation.
