# Proposal: Retire missing-target doc links

______________________________________________________________________

## Why

After the archived-link root cause fix landed, the full documentation link audit still reported 70
broken links. Those remaining failures were a separate class of debt:

- optional local consumer paths such as `.ai/mcp/mcp.json`
- runtime artifact and evidence paths under `var/` that are not committed
- one active change spec link with incorrect repo-root relative depth

Those references are still useful as path examples or historical evidence locations, but presenting
them as live Markdown links is incorrect when the repository does not actually contain the target.
That leaves the full doc-link audit red for documentation-only debt rather than for real broken
repo navigation.

______________________________________________________________________

## What Changes

In scope:

- replace dead Markdown links to non-tracked `.ai/...` and `var/...` paths with literal code path
  references
- repair the final tracked repo-root relative link that still points one directory too shallow
- re-run the full documentation link audit until it reports zero broken links

Out of scope:

- creating placeholder `.ai/` or `var/` files just to satisfy the link checker
- changing runtime artifact retention policy or local AI consumer layout
- rewriting unrelated wording outside the missing-target link cleanup

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: governed docs MUST render non-tracked local or runtime path references as
  literal code instead of dead Markdown links; facet:lifecycle=validation; facet:surface=docs;
  facet:consumer=human,agent; facet:authority=repo-local
- `change-lifecycle`: active and archived change artifacts MUST keep tracked repo links valid and
  MUST render non-tracked local/runtime path references as literal code; facet:lifecycle=validation;
  facet:surface=docs,cli; facet:consumer=human,agent; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [`.aiassistant/rules/mcp-tooling.md`](../../../../.aiassistant/rules/mcp-tooling.md)
  - [`docs/guides/reference/format-selection-guide.md`](../../../../docs/guides/reference/format-selection-guide.md)
  - [`docs/guides/reference/repo-layout.md`](../../../../docs/guides/reference/repo-layout.md)
  - [`docs/operations/blueprint/`](../../../../docs/operations/blueprint/)
  - [`openspec/changes/archive/`](../../../../openspec/changes/archive/)
  - [`openspec/changes/cover-root-startup-in-compat-scan/specs/proof-lane-execution/spec.md`](../../../../openspec/changes/cover-root-startup-in-compat-scan/specs/proof-lane-execution/spec.md)

- Interfaces, migrations, or operational risks:

  - documentation consumers lose dead clickable links but keep the referenced path text
