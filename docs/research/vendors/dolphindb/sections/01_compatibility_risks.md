# 01 Overview and Fit: Compatibility Risks

## 1.7 Compatibility and Upgrade Risks (Baseline: see 1.9)

Note: These items are version-specific; revalidate against release notes and update 1.9 on each upgrade.

### 1.7.1 SQL and semantic changes

- GROUP BY aliases must be defined in GROUP BY.
- Matrix-to-table column names now use variable name prefixes.
- `toJson` matrix name field behavior adjusted.

### 1.7.2 Type and function behavior

- `string/symbol/blob` return same shapes for table/tuple/dict.
- `string` no longer supports array vectors.
- `all/any` semantics adjusted for row/column.
- `iif` requires matching true/false types.
- DECIMAL matrix functions return matrices.

### 1.7.3 Orca and streaming changes

- Orca APIs remove `capacity:size`.
- `dropStreamGraph` does not drop stream tables unless `includeTables=true`.
- HA stream tables forbid `undef`.

### 1.7.4 Other compatibility notes

- See 1.9 for versioned limits and constraints.
- `objectComponent` returns left/operator/right.
- `loadText` parses boolean empty values as null.
- `enlist/flatten` dictionary behavior updated.
