# IDE Templates

Tracked IDE templates for consistent, cross-platform settings.

---

## Role

- **Role**: Template inputs (synced from SSOT).
- **Consumers**: `scripts.run.run_ide_apply` and local IDE settings.

---

## PyCharm

- Template: [`.config/ide/pycharm/`](pycharm/)
- Module file: [`.config/ide/pycharm/project.iml`](pycharm/project.iml)
- Sync template from SSOT: `just ide-sync`
- Apply to local `.idea` after opening the project: `python -m scripts.run.run_ide_apply` (or
  `just ide-apply`, or `python -m scripts.sync.sync_ide_settings --ide-dir .idea`)

---

## References

See [`docs/guides/reference/ide-tooling.md`](../../docs/guides/reference/ide-tooling.md) for
details.
