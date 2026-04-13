# Resource URI Migration Notice

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Purpose

- Standardize script references on `resource.uri` and resource packs.
- Remove ambiguity from legacy SQL/DDB path metadata keys.
- Keep CI policy checks deterministic and auditable.

______________________________________________________________________

## What Changed

- Resource URIs are the primary script locator (`res://<pack>/<path>@<version>`).
- CI enforces a script-literal gate to prevent legacy path keys and hard-coded script paths.
- Resource packs + registry/lock are the canonical source of script files.

______________________________________________________________________

## Required Actions

1. Identify pipelines still using legacy SQL/DDB path metadata keys.
1. Register scripts in resource packs and map them to `resource.uri`.
1. Set `resource.type` to `sql` or `ddb` in step metadata.
1. Keep `sql.params` / `ddb.params` unchanged; only the script locator moves.
1. Validate locally with:

- `python -m scripts.checks.check_script_literals`
- `python -m scripts.run.run_policy`

______________________________________________________________________

## Quick Validation

```bash
python -m scripts.checks.check_script_literals
python -m scripts.run.run_policy
```

______________________________________________________________________

## FAQ

**Q: Why is the legacy path approach blocked in CI?** A: It is ambiguous across packs and
environments; `resource.uri` resolves deterministically through registry + lock.

**Q: Can I use local files while migrating?** A: Use resource packs for committed scripts. Local
file paths are for development only and should not be relied on in CI.

**Q: What should I do if a URI is missing?** A: Register the script in the pack, update the
registry/lock, then re-run policy.

______________________________________________________________________

## References

- [`openspec/changes/archive/2026-02-25-resource-uri-migration/proposal.md`](../../../openspec/changes/archive/2026-02-25-resource-uri-migration/proposal.md)
- [`docs/guides/data-platform/metadata-policy.md`](../data-platform/metadata-policy.md)
- [`docs/guides/data-platform/connectors/sql-and-dolphindb.md`](../data-platform/connectors/sql-and-dolphindb.md)
