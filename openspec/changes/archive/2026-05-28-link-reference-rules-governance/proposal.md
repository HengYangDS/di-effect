# Proposal: Link Reference Rules Governance

## Why

Tracked documentation uses generic `([source][ref-*])` link text for many code, decision, proof, and
registry references. That wording is too weak: the visible link text does not state why the target
matters, and different docs express the same relationship with inconsistent phrasing.

The issue is not only authored prose. The Markdown reference-break normalizer can generate
`([source][ref-*])` when it splits long standalone links, so the repository has no construction-time
or check-time boundary preventing the pattern from recurring.

Rules guidance has the same concern in a higher layer: rules already define authority order and the
rule kernel, but they do not state the reference-text contract that keeps rules and docs from
turning links into opaque placeholders. The fix belongs in existing document/rule surfaces, not in a
new policy layer.

## What Changes

- Define semantic reference text as the documentation and rules convention: link labels must name
  the target's role or concrete identity, not use a placeholder such as `source`.
- Update the Markdown reference-break normalizer so generated continuation links use role labels
  such as `implementation`, `proof`, `authority`, or `reference`.
- Add a documentation content check that rejects generic `[source]` reference labels in tracked
  Markdown.
- Replace generic `([source][ref-*])` references in the live docs/rules/config/tooling surfaces
  touched by this change while leaving archived history, generated copies, and unrelated live
  OpenSpec capability specs to their own change lifecycle.
- Clarify the rules system placement so rules own activation, evidence, stop behavior, and reference
  semantics rather than duplicate facts.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-text; reuse=extend; change=governed Markdown must
  use semantic link labels and checks must reject generic source placeholders; facet:surface=docs;
  facet:lifecycle=validation

## Non-Goals

- No new documentation policy store.
- No rewrite of archived OpenSpec changes, generated documentation, or local CI build copies.
- No cross-capability rewrite of live OpenSpec proof specs merely to change link labels; those specs
  must move through their own matching deltas when their prose is otherwise touched.
- No broad rules-system rearchitecture beyond the missing reference-text contract.
- No new external linter or prose engine.

## Impact

- New and changed docs fail fast when they introduce `[source]` as link text.
- Long-link normalization remains deterministic but no longer creates generic `source` labels.
- Rules guidance becomes clearer about what belongs in rules versus SSOT/config/schema owners.
