# Resource URI Migration Notice

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Purpose

- Standardize script references on `resource.uri` and resource packs.
- Remove ambiguity from older SQL/DDB path metadata keys.
- Keep CI policy checks deterministic and auditable.

---

## What Changed

- Resource URIs are the primary script locator (`res://<pack>/<path>@<version>`).
- CI enforces a command-literal gate to prevent older path keys and hard-coded code artifact paths.
- Resource packs + registry/lock are the canonical source of script files.

---

## Required Actions

1. Identify pipelines still using older SQL/DDB path metadata keys.
1. Register code artifacts in resource packs and map them to `resource.uri`.
1. Set `resource.type` to `sql` or `ddb` in step metadata.
1. Keep `sql.params` / `ddb.params` unchanged; only the script locator moves.
1. Validate locally with:

- `di-effect repo check policy command-literals`
- `di-effect policy run`

---

## Quick Validation

```bash
di-effect repo check policy command-literals
di-effect policy run
```

---

## FAQ

**Q: Why is the older path approach blocked in CI?** A: It is ambiguous across packs and
environments; `resource.uri` resolves deterministically through registry + lock.

**Q: Can I use local files while migrating?** A: Use resource packs for committed repo automation.
Local file paths are for development only and should not be relied on in CI.

**Q: What should I do if a URI is missing?** A: Register the script in the pack, update the
registry/lock, then re-run policy.

---

## References

- [`docs/guides/data-platform/metadata-policy.md`](../data-platform/metadata-policy.md)
- [`docs/guides/data-platform/connectors/sql-and-dolphindb.md`][ref-1]

[ref-1]: ../data-platform/connectors/sql-and-dolphindb.md
