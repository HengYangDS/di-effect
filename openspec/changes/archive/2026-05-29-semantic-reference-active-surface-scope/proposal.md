# Proposal: Semantic Reference Active Surface Scope

## Why

The repository already rejects generic visible link labels such as `source` and `reference`, and it
already rejects mechanical reference keys such as `[ref-1]` for the rules surface. That rule is too
narrow for the active repository surfaces agents actually read.

Root project entrypoints, top-level subsystem READMEs, live OpenSpec specs, active OpenSpec change
guidance, and retained skill bodies still used mechanical reference keys. That left the link
taxonomy half-governed: rules looked intentional, while adjacent active surfaces could still hide
authority, proof, config, implementation, skill, and runbook roles behind ordinal placeholders.

## What Changes

- Extend the native Markdown reference-key policy to active repository entrypoints, live OpenSpec
  specs, active OpenSpec change guidance, top-level subsystem READMEs, and tracked skill Markdown.
- Rename existing active-surface `[ref-N]` keys in that scope to prefix-qualified semantic keys.
- Keep archive paths excluded from enforcement so historical records remain faithful.
- Add focused tests and a document-lifecycle scenario proving the widened scope uses the existing
  policy and checker.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=semantic-reference-labels; reuse=extend; change=active repository
  entrypoints, live OpenSpec specs, active OpenSpec changes, and tracked skill Markdown must use
  prefix-qualified semantic reference keys through the native Markdown policy;
  facet:surface=docs,skills; facet:lifecycle=validation
- `change-lifecycle`: subject=live-spec-diff; reuse=extend; change=live spec diff scope checks must
  ignore rendered-prose-equivalent Markdown link metadata changes while still blocking capability
  text edits without matching deltas; facet:surface=docs; facet:lifecycle=validation

## Non-Goals

- No second Markdown rules engine, linter, formatter, or prose style registry.
- No mass rewrite of archived OpenSpec changes or archived historical docs.
- No repository-wide `docs/**/*.md` scope expansion in this change; broad governed docs rollout
  requires a separate inventory-backed migration because current live docs contain many historical
  ordinal keys.

## Impact

- `di-effect docs check content reference-labels` now blocks ordinal reference keys on more active
  surfaces.
- Skill and OpenSpec authors must name the role of a reference key, not its position in the file.
- Archived records remain readable history and are not forced into current style.
