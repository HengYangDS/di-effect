# IDE Templates

This directory contains tracked IDE templates for consistent, cross-platform
settings.

## PyCharm

- Template: `.config/ide/pycharm`
- Sync template from SSOT: `make ide-sync`
- Apply to local `.idea` after opening the project: `python scripts/run/run_ide_apply.py`
  (or `make ide-apply`, or `python scripts/sync/sync_ide_settings.py --ide-dir .idea`)

See `docs/ssot/guides/reference/10_IDE_TOOLING.md` for details.
