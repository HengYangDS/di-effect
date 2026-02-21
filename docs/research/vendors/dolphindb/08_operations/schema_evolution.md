# 10 Ops Productization: Schema Evolution

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-10.09 Schema Evolution and Regression

- Prefer additive fields to avoid breaking changes.
- Critical fields require dual-write and comparison.
- Maintain equivalent views across versions for smooth migration.
- Version `schema.name` and `schema.version` with backward compatibility.
- Non-backward changes require replay windows and rollback paths.
- Use PIT/patch mechanisms to avoid rewriting hot tables.
