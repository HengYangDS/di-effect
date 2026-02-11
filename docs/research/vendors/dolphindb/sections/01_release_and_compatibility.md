# 01 Overview and Fit: Release and Compatibility

## 1.5 Release Notes Highlights (Server 3.00.4)

### New features

- MCP Server support (including Dify integration and clustered deployment).
- HTTP SSO support with `oauthAllowPasswordLoginNodes`.
- Low-latency engine license control.
- New functions: `attributeTypes`, `histogram`, and related helpers.
- Expanded FICC pricing and curve construction functions.

### Improvements

- `subscribeTable` thread allocation tuning.
- `createCrossSectionalEngine` supports columnar tuples.
- Orca stream table permissions and cross-cluster subscription enhancements.
- Partition pruning and TIMESTAMP partition query optimizations.

### Fixes

- Reactive State Engine low-latency write crash.
- TSDB crash when `sortKey` is SYMBOL.
- Streaming SQL camelCase parsing error.
- WebSocket subscription pushing empty results.

### Recent milestones (3.00.0-3.00.3)

- 3.00.3: access control parameters, `histogram`, `attributeTypes`.
- 3.00.2: script logging controls, `gmd5/rowGmd5`.
- 3.00.1: `getDBAccess/getTableAccess`, `hmac`, window function enhancements.
- 3.00.0: migration backup/restore settings, risk metrics functions.

## 1.6 SDK and Plugin Updates

- Python API 3.0.4: `SimpleDBConnectionPool`, Orca stream table writes, reconnect and logging improvements.
- Java API 3.00.4: `StreamingSQLClient`, MTW for Orca stream tables, vector creation and base type writes.
- Plugins 3.00.0: Kafka SSL auth, AWS S3 private endpoints, httpClient `httpPut`/`httpDelete`, kdb+ nested list and compression.

## 1.7 Compatibility and Upgrade Risks (Server 3.00.4)

### SQL and semantic changes

- GROUP BY aliases must be defined in GROUP BY.
- Matrix-to-table column names now use variable name prefixes.
- `toJson` matrix name field behavior adjusted.

### Type and function behavior

- `string/symbol/blob` return same shapes for table/tuple/dict.
- `string` no longer supports array vectors.
- `all/any` semantics adjusted for row/column.
- `iif` requires matching true/false types.
- DECIMAL matrix functions return matrices.

### Orca and streaming changes

- Orca APIs remove `capacity:size`.
- `dropStreamGraph` does not drop stream tables unless `includeTables=true`.
- HA stream tables forbid `undef`.

### Other compatibility notes

- `unifiedExpr` parameter limit is 1024.
- `objectComponent` returns left/operator/right.
- `loadText` parses boolean empty values as null.
- `enlist/flatten` dictionary behavior updated.
