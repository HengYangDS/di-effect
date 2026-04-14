---
Status: stable
Date: 2026-04-14
---

# Ops Productization: Schema Evolution

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-10.09 Schema Evolution and Regression

- Prefer additive fields to avoid breaking changes.
- Critical fields require dual-write and comparison.
- Maintain equivalent views across versions for smooth migration.
- Version `schema.name` and `schema.version` with backward compatibility.
- Non-backward changes require replay windows and rollback paths.
- Use PIT/patch mechanisms to avoid rewriting hot tables.