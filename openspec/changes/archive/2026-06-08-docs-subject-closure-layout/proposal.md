# Proposal: Docs Subject Closure Layout

---

## Why

The documentation surface already declares the correct kernel discipline: path layout is storage,
current knowledge resolves through subject authority, and generated views must not become truth. The
current physical docs tree still carries two avoidable parallel expressions:

- `docs/onboarding/` duplicates the guide role already owned by `docs/guides/`.
- `docs/zones/` duplicates the portal and generated zone-map role without owning authority.

At the same time, the agent manifest does not expose registered machine documents, and the fact
ledger reports only sparse document relations. Agents still have to search prose instead of
resolving subject closure from existing control inputs.

This change keeps the existing Tao, OpenSpec, DocOS, RepoOS, skills, and MCP ownership boundaries,
but compacts the docs physical tree and extends generated DocOS artifacts so humans and agents use
the same subject-authority facts without adding a new platform or a parallel ledger file.

---

## What Changes

In scope:

- Move onboarding documents under `docs/guides/onboarding/`.
- Remove `docs/zones/` as an authored top-level docs zone and preserve its content in the portal
  surface.
- Update DocOS metadata, redirects, collections, generated catalog, and Sphinx navigation for the
  compacted physical layout.
- Extend `agent_manifest.json` generation so machine documents discovered through registry entries
  and sidecars are exposed to agents.
- Extend `fact_ledger.json` generation with `subject_closures` derived from existing registry,
  stable-path, machine-doc, and OpenSpec capability inputs.
- Add MCP-readable subject closure helpers that read the generated ledger rather than scraping
  Markdown first.

Out of scope:

- No new documentation platform.
- No new `subject_ledger.json` or parallel knowledge database.
- No relocation of `system/`, `openspec/`, `rules/`, `skills/`, `.config/`, `tools/`, `packages/`,
  `tests/`, or `var/`.
- No Backstage, Antora, or MkDocs adoption in this change.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `document-lifecycle`: subject=docs-subject-closure-layout; reuse=extend; change=compact docs
  physical layout while preserving subject-authority metadata in generated DocOS artifacts;
  facet:lifecycle=implementation,validation; facet:surface=docs,schema; facet:authority=repo-local;
  facet:consumer=human,agent,hybrid
- `agent-surface-contracts`: subject=agent-docos-machine-doc-discovery; reuse=extend; change=expose
  machine documents and subject closures through generated agent-facing artifacts;
  facet:lifecycle=implementation,validation; facet:surface=docs,mcp,skills,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid
- `mcp-configuration-governance`: subject=mcp-subject-closure-query; reuse=extend; change=add
  structure-first subject closure query tools over generated DocOS facts;
  facet:lifecycle=implementation,validation; facet:surface=mcp,docs; facet:authority=repo-local;
  facet:consumer=agent

---

## Impact

- Affected docs and metadata:

  - `docs/onboarding/**`
  - `docs/guides/onboarding/**`
  - `docs/zones/README.md`
  - `docs/portal/README.md`
  - `docs/_meta/**`
  - `docs/index.rst`

- Affected implementation:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/artifacts/manifest.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/artifacts/fact_ledger.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/ssot.py`

- Operational risk:

  - Medium. The change touches generated artifacts and navigation paths. It must preserve redirects
    for moved docs and fail closed when subject closure inputs are incomplete.
