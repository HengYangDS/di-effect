# 01 Overview and Fit: Compatibility Risks

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-01.07 Compatibility and Upgrade Risks (Baseline: per DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`)

Note: These items are version-specific; revalidate against release notes and update DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md` on each upgrade.

### DDB-01.07.01 SQL and semantic changes

- GROUP BY aliases must be defined in GROUP BY.
- Matrix-to-table column names now use variable name prefixes.
- `toJson` matrix name field behavior adjusted.

### DDB-01.07.02 Type and function behavior

- `string/symbol/blob` return same shapes for table/tuple/dict.
- `string` no longer supports array vectors.
- `all/any` semantics adjusted for row/column.
- `iif` requires matching true/false types.
- DECIMAL matrix functions return matrices.

### DDB-01.07.03 Orca and streaming changes

- Orca APIs remove `capacity:size`.
- `dropStreamGraph` does not drop stream tables unless `includeTables=true`.
- HA stream tables forbid `undef`.

### DDB-01.07.04 Other compatibility notes

- Versioned limits and constraints: DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- `objectComponent` returns left/operator/right.
- `loadText` parses boolean empty values as null.
- `enlist/flatten` dictionary behavior updated.
- Runtime support changes follow DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
