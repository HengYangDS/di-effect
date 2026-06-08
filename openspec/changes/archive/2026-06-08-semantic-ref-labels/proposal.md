# Proposal: Semantic Reference Labels

---

## Why

Active Markdown surfaces still use ordinal reference keys such as `[ref-1]`. The visible link text
can be semantic, but the reference key itself becomes an unstable local counter that hides the
target role and makes diff review harder.

The native Markdown policy already rejects ordinal keys on selected surfaces. This change extends
that contract across live governed documentation and updates the generated decision projections so
they do not reintroduce ordinal keys.

---

## What Changes

In scope:

- Replace live non-archive Markdown `[ref-N]` reference keys with prefix-qualified semantic keys.
- Collapse duplicate definitions that point at the same target in one file.
- Expand native Markdown policy scope from selected docs to all live `docs/**/*.md` files.
- Update decision artifact generators and registry metadata that previously emitted `[ref-1]`.

Out of scope:

- Rewriting archived historical records solely for reference-key cleanup.
- Removing negative examples in tests or specs that intentionally assert `[ref-1]` is rejected.
- Changing link targets or visible link text when the existing text is already semantic.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-labels; reuse=extend; facet:lifecycle=active;
  facet:surface=docs; facet:authority=doc-native-markdown-policy; change=live governed Markdown
  reference keys use prefix-qualified semantic labels instead of ordinal `ref-N` counters.

---

## Impact

- Affected docs:

  - Live docs under `docs/`, active OpenSpec specs/change docs, rules, system, and skills.
  - Generated decision projection outputs and the generators that render them.

- Interfaces, migrations, or operational risks:

  - Archive surfaces and negative proof fixtures keep ordinal examples only as historical or
    rejection evidence.
  - The reference-label checker now has a wider live-doc scope through the existing native Markdown
    policy.
