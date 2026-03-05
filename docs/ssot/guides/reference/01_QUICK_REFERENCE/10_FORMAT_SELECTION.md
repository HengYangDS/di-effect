# Format Selection

- **Status**: Active

- **Last Updated**: 2026-03-05

- **Reference map**: [DI+Effect Framework - Quick Reference](../01_QUICK_REFERENCE.md)

- Compliance report: `python -m scripts.run.run_compliance_report`.

- Compliance diff: `python -m scripts.maintenance.diff_compliance_report --baseline <path>`.

- Migration audit: `python -m scripts.maintenance.format_migration_audit`.

- Migration audit by owner: `python -m scripts.maintenance.format_migration_audit --owner <owner>`.

- Template scaffold: `python -m scripts.maintenance.scaffold_format_templates`.

- Template schema check: `python -m scripts.checks.check_format_template_schema`.

- Format advisor: `di-effect doctor format --path <file>`.

- Format advisor JSON: `di-effect doctor format --path <file> --json` (add `--strict` to fail on
  violations).

- Format policy check (changed, blocking): `python -m scripts.checks.check_format_selection --changed-only`.

- Format policy check (full, warning): `python -m scripts.checks.check_format_selection --warn-only`.

- `.txt` is conditional (requirements/snapshots/approved exceptions only); prose docs use `.md`.

- `.log` and `.jsonl` are runtime artifacts and must stay under `var/`.

Example (JSON output + strict):

```bash
di-effect doctor format --path .config/lint/markdown/mermaid.json --json --strict
```
