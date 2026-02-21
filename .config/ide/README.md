# IDE Templates

This directory contains tracked IDE templates for consistent, cross-platform
settings.

______________________________________________________________________

## PyCharm

- Template: `.config/ide/pycharm`
- Sync template from SSOT: `make ide-sync`
- Apply to local `.idea` after opening the project: `python -m scripts.run.run_ide_apply`
  (or `make ide-apply`, or `python -m scripts.sync.sync_ide_settings --ide-dir .idea`)

See `docs/ssot/guides/reference/10_IDE_TOOLING.md` for details.
