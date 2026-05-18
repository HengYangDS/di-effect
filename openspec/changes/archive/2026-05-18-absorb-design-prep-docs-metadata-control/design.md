# Design: absorb-design-prep-docs-metadata-control

---

## Context

Direct comparison shows that the retained docs metadata-control files are not canonical
replacements:

- retained `collections.toml` is older than current `dev`, removes current architecture and decision
  collection entries, and references missing data-platform and legacy coordination docs;
- retained `redirects.toml` expands from 32 to 354 redirect entries, but most targets are absent in
  current `dev`.

Current `docs/_meta/collections.toml` also contains one stale missing entry for a quant private-fund
agent operating-model guide. Removing that entry lets the collection point only at existing current
surfaces while still preserving the agent collection around rules and coordination docs.

---

## Goals / Non-Goals

**Goals:**

- Absorb only valid collection metadata that resolves to existing current docs.
- Reject invalid retained redirect metadata.
- Keep DocOS generated catalog output synchronized.

**Non-Goals:**

- Mass-importing retained redirect routes.
- Creating missing docs to satisfy stale retained metadata.
- Reworking the whole portal taxonomy.

---

## Decisions

- Add the existing data-platform collection leaves from the retained hint:

  - `docs/guides/data-platform/data-platform-overview.md`
  - `docs/guides/data-platform/ir-execution-architecture.md`
  - `docs/guides/data-platform/governance-observability.md`
  - `docs/guides/data-platform/quant-platform-blueprint.md`

- Do not add retained collection leaves that are missing in current `dev`.
- Do not copy retained redirect entries whose targets are missing.
- Treat retained `redirects.toml` as rejected evidence, not future migration truth.

---

## Validation Plan

- Run OpenSpec change/spec validation and archive-layout checks.
- Run DocOS artifact and registry sync checks.
- Run fast docs checks.
- Run design-prep resolution, terminal, and triage accounting.

---

## Open Questions

- None.
