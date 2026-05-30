# Proposal: Semantic README Reference Keys

---

## Why

The semantic Markdown reference-label gate already rejects generic visible link labels such as
`source` and `reference`, and it rejects ordinal reference keys on active governed surfaces.
However, package and tool README files remain outside the semantic reference-key scope, so live
project documentation can still carry `[ref-1]` style link definitions even when equivalent root,
rules, skills, and OpenSpec surfaces would fail.

That is a real mechanism gap: the repository has one Markdown policy owner, but two live README
classes still preserve generic key style by omission.

---

## What Changes

In scope:

- Extend the existing native Markdown policy so package README files and tool README files require
  semantic reference keys.
- Rename existing ordinal reference keys in package and tool README files to role-prefixed keys.
- Add focused policy test coverage for the expanded README scope.
- Add an OpenSpec document-lifecycle scenario for package and tool README reference-key governance.

Out of scope:

- Rewriting historical archive or planning documents.
- Adding a second Markdown parser, formatter, or policy file.
- Changing visible link-label semantics beyond the existing `source` and `reference` policy.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-readme-reference-keys; reuse=extend; change=live package
  and tool README files use the existing native Markdown semantic reference-key policy instead of
  preserving ordinal `[ref-N]` keys by omission; facet:surface=docs; facet:lifecycle=validation

---

## Impact

- Affected policy and tests:

  - `.config/tooling/repo/doc_native_markdown.toml`
  - `tests/unit/di_effect_tooling/docs/content/markdown/test_reference_labels.py`

- Affected docs:

  - `packages/*/README.md` files that contained ordinal reference keys before this change.
  - `tools/*/README.md` files that contained ordinal reference keys before this change.

- Operational risk:

  - The default `di-effect docs check content reference-labels` gate becomes stricter for live
    README surfaces.
  - Existing archive and planning records remain intentionally outside this batch.
