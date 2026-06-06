# Proposal: Remote CI Markdown Format Fix

---

## Why

GitLab pipeline `2373` showed that remote changed-scope docs checks include the full pushed ref
delta, including live OpenSpec specs and archived OpenSpec proposals from prior local closeouts. A
local task-scoped proof can miss earlier unpushed archive formatting drift when several commits are
published together.

## What Changes

- Format the live repo ontology OpenSpec spec with the repository markdown formatter.
- Format archived OpenSpec proposals/designs that remote docs checks flagged.
- Add document-lifecycle coverage for remote changed-scope markdown format proof across live and
  archived OpenSpec markdown.

## Non-Goals

- No content rewrite beyond formatter output.
- No OpenSpec CLI lifecycle semantic change.
- No CI template or runner capacity change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=remote-changed-scope-openspec-markdown-format; reuse=extend;
  change=remote changed-scope docs proof must enforce repository markdown formatter output across
  live and archived OpenSpec markdown; facet:lifecycle=validation,archive; facet:surface=docs;
  facet:authority=repo-local
