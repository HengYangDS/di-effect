# Proposal: Preserve Desktop Commander Download Guard

______________________________________________________________________

## Why

The shared MCP catalog keeps `desktop-commander` in the local-client tool surface,
so any launcher-level runtime guard for that server has to stay in tracked MCP
configuration rather than in ad hoc host setup. Updating the shared definition to
`@wonderwhy-er/desktop-commander@0.2.38` without preserving the explicit
`PUPPETEER_SKIP_DOWNLOAD=1` launcher env would leave local installs and rendered
payloads exposed to avoidable Puppeteer download behavior during bootstrap.

This change records that narrow contract update as tracked work so the catalog,
generated pkgdata overlays, and generated example payloads stay aligned.

______________________________________________________________________

## What Changes

In scope:

- Update the shared `desktop-commander` server definition in the MCP catalog to
  `@wonderwhy-er/desktop-commander@0.2.38`.
- Preserve `PUPPETEER_SKIP_DOWNLOAD=1` as tracked server-local launcher env for
  the shared `desktop-commander` definition.
- Re-sync generated pkgdata and example overlays that materialize the shared MCP
  catalog contract.
- Validate that rendered local-client MCP payloads still expose the guarded
  `desktop-commander` definition.

Out of scope:

- Changing MCP target adaptation rules or profile composition.
- Adding new MCP servers or changing local-client export selection.
- Changing `desktop-commander` behavior beyond the tracked launcher version and
  env contract.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `mcp-configuration-governance`: change=preserve the shared
  `desktop-commander` launcher env contract in catalog-owned and generated MCP
  payloads so local-client projections can suppress Puppeteer download behavior
  without moving that responsibility outside the tracked MCP configuration layer

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/mcp/catalog.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp.shared.json`
  - `tools/mcp/mcp.shared.example.json`

- Interfaces, migrations, or operational risks:

  - No profile topology or export-name changes.
  - Existing local-client projections continue to include `desktop-commander`.
  - Validation remains configuration-focused: MCP sync checks, render proof,
    assembly validation, and launcher startup proof.
