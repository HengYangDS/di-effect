# DolphinDB Ecosystem Constraints (SSOT)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

> **Goal**: Keep connectors and plugins aligned with server baselines.

Key constraints:

- Plugin version branches must match the DolphinDB server version; load only aligned plugins.
- Prefer the Grafana backend data source; the front-end plugin is not maintained.
- Evidence bundles for DolphinDB pipelines should include plugin inventory and connector versions.

Notes:

- Connector and plugin baselines are tracked in research and promoted when validated.
- Record plugin inventory and connector versions in PoC and E2E evidence packs.
