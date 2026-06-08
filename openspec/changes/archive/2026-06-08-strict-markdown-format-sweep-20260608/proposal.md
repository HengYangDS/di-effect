# Proposal: Strict Markdown Format Sweep

---

## Why

Protected branch pre-push reached the strict quality audit and failed on Markdown formatting in
examples documentation and archived OpenSpec records. The failures are formatter drift only; the
affected docs and archives already carry their intended semantics.

## What Changes

- Run `di-effect docs format markdown` on the examples docs and archived OpenSpec files reported by
  strict audit.
- Include the additional archive file found by a full strict-audit rerun.
- Archive this repair under the existing document-lifecycle Markdown formatter contract.

## Non-Goals

- No semantic documentation rewrites.
- No changes to examples catalog data or generated DocOS artifacts unless the generator reports
  drift.
- No Markdown lint policy changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=strict-markdown-format-sweep; reuse=extend; change=full pre-push
  strict audit Markdown format failures are closed through `di-effect docs format markdown`;
  facet:lifecycle=validation; facet:surface=docs; facet:authority=repo-local

## Impact

- `examples/README.md`
- `examples/catalog-governance.md`
- `examples/index.md`
- archived OpenSpec files under `openspec/changes/archive/2026-06-08-*`
