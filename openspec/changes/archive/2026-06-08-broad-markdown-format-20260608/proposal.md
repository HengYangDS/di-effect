# Proposal: Broad Markdown Format Repair

---

## Why

The broad local policy pass surfaced Markdown formatter drift in governed README surfaces under
environment, examples, and tools paths. The drift is formatting-only, but those surfaces participate
in repository workflow and documentation contracts, so the repair needs an explicit OpenSpec record.

## What Changes

- Run `di-effect docs format markdown` on the README and examples files reported by the broad policy
  pass.
- Keep the affected content semantic-equivalent; only repository formatter wrapping changes are in
  scope.
- Archive this repair under the existing document-lifecycle Markdown formatter contract.

## Non-Goals

- No semantic rewrite of environment, examples, or tool guidance.
- No examples catalog data changes.
- No Markdown policy or formatter rule changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=broad-markdown-format; reuse=extend; change=broad policy Markdown
  format failures across governed README and examples surfaces are closed through
  `di-effect docs format markdown`; facet:lifecycle=validation; facet:surface=docs;
  facet:authority=repo-local

## Impact

- `.config/env/README.md`
- `.config/env/tools/README.md`
- `examples/README.md`
- `examples/catalog-governance.md`
- `examples/index.md`
- `tools/README.md`
