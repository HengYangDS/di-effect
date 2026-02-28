# Resource URI Migration Notice

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa ->
  Shu -> Yong)

Back: [README.md](README.md)

---

## Purpose

- Standardize script references on `resource.uri` and resource packs.
- Remove ambiguity from legacy SQL/DDB path metadata keys.
- Keep CI policy checks deterministic and auditable.

---

## What Changed

- Resource URIs are the primary script locator (`res://<pack>/<path>@<version>`).
- CI enforces a script-literal gate to prevent legacy path keys and hard-coded script paths.
- Resource packs + registry/lock are the canonical source of script files.

---

## Required Actions

1. Identify pipelines still using legacy SQL/DDB path metadata keys.
2. Register scripts in resource packs and map them to `resource.uri`.
3. Set `resource.type` to `sql` or `ddb` in step metadata.
4. Keep `sql.params` / `ddb.params` unchanged; only the script locator moves.
5. Validate locally with:
   - `python -m scripts.checks.check_script_literals`
   - `python -m scripts.run.run_policy`

---

## Quick Validation

```bash
python -m scripts.checks.check_script_literals
python -m scripts.run.run_policy
```

---

## FAQ

**Q: Why is the legacy path approach blocked in CI?** A: It is ambiguous across packs and
environments; `resource.uri` resolves deterministically through registry + lock.

**Q: Can I use local files while migrating?** A: Use resource packs for committed scripts. Local
file paths are for development only and should not be relied on in CI.

**Q: What should I do if a URI is missing?** A: Register the script in the pack, update the
registry/lock, then re-run policy.

---

## References

- `changes/2026-02-25-resource-uri-migration.md`
- `docs/ssot/guides/data-platform/02_METADATA_POLICY.md`
- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md`
