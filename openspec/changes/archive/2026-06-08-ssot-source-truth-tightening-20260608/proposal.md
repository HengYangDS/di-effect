# Proposal: SSOT And Source-Of-Truth Semantic Tightening

---

## Why

The repository uses SSOT as a principle for "Single Source of Truth", but several local labels and
navigation phrases treat SSOT as a loose prestige marker. Nearby phrases such as "source of truth",
"canonical truth", and "authority" can also become too broad when they do not name the exact owner
surface or subject.

That weakens repository navigation: readers cannot tell whether a document is the truth for a
principle, a generated projection, a runtime contract, or historical evidence.

## What Changes

In scope:

- Preserve SSOT as the explicit Single Source of Truth principle.
- Narrow `SSOT-*` labels and headings so they name the concrete subject whose truth is centralized.
- Reword overly broad source-of-truth and canonical-truth claims to identify the owner surface,
  projection, registry, or evidence boundary they actually govern.
- Add policy or test coverage where the repository can cheaply reject future broad SSOT labels.

Out of scope:

- Renaming the SSOT principle itself.
- Rewriting archived historical evidence except where active navigation still treats it as current
  truth.
- Introducing compatibility aliases for renamed labels.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=ssot-source-truth-semantics; reuse=extend; change=SSOT and
  source-of-truth terminology must name the exact governed subject and owner surface rather than
  acting as broad authority language; facet:lifecycle=governance,validation; facet:surface=docs;
  facet:authority=repo-local

## Impact

- Active documentation and metadata using SSOT/source-of-truth language.
- Naming policy or focused tests for future SSOT-like labels.
- Taxonomy governance requirements for exact owner-surface language.
