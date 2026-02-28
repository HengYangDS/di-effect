# Resource Resolution Behavior (Summary)

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

- Preferred: `res://` URIs resolved via the registry or pack layout.

- Accepted: `file://` and absolute paths for local development only (requires strict=false).

- Pack-relative paths are no longer supported; use `res://` URIs for reproducible runs.
