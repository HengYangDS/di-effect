# IDE Templates

Tracked IDE templates for consistent, cross-platform settings.

---

## Role

- **Role**: Template inputs (synced from SSOT).
- **Consumers**: `di-effect workspace ide apply` and local IDE settings.

---

## PyCharm

- Template: [`.config/ide/pycharm/`](pycharm/)
- Module file: [`.config/ide/pycharm/project.iml`](pycharm/project.iml)
- Check tracked template against SSOT:
  `di-effect workspace ide sync --check --ide-dir .config/ide/pycharm`
- Apply to local `.idea` after opening the project: `di-effect workspace ide apply` or
  `di-effect workspace ide sync --ide-dir .idea`

---

## References

See [`docs/guides/reference/ide-tooling.md`](../../docs/guides/reference/ide-tooling.md) for
details.
