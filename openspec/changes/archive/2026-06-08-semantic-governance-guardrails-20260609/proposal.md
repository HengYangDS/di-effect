# Proposal: Semantic Governance Guardrails

---

## Why

The reference-label checker already rejects ordinal keys such as `ref-1` on governed docs and
OpenSpec surfaces, but active examples Markdown still sat outside the semantic key scope. That left
`examples/index.md` and `examples/reference.md` with ordinal reference keys even though they are
active navigation and lookup surfaces.

Examples are user-facing repository surfaces, so their Markdown reference keys must follow the same
semantic prefix taxonomy as docs, rules, skills, and live OpenSpec.

## What Changes

In scope:

- Add `examples/**/*.md` to the native Markdown semantic reference-key scope.
- Replace active examples `ref-1` keys with `implementation-example-catalog`.
- Update the documentation style guide and document-lifecycle spec to name examples as governed live
  Markdown for reference-label checks.
- Add tests proving default reference-label selection covers examples Markdown.

Out of scope:

- Rewriting archived historical documents.
- Changing negative test fixtures that intentionally include rejected ordinal keys.
- Broad Markdown formatting outside the touched examples and policy surfaces.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-governance-guardrails; reuse=extend; change=active examples
  Markdown must use semantic reference keys under the native Markdown policy;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

## Impact

- Native Markdown reference-label policy and tests.
- Active examples Markdown reference keys.
- Document lifecycle guidance and style guide wording.
