# 00 Documentation Audit

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Overview](../../guides/data-platform/00_INTRO/02_OVERVIEW.md)
- **Back**: [00_STATUS.md](00_STATUS.md)

---

## Scope

This report summarizes freshness compliance for governed documentation. Rules are defined in
`.config/tooling/docs/governance.toml` and enforced by
`python -m scripts.checks.check_doc_freshness`.

<!-- DOC-AUTO: doc_freshness_audit -->

- Governed docs: 344
- Stale (age): 0
- Missing metadata: 0
- All governed docs are within freshness windows.

<!-- /DOC-AUTO -->

---

## How to use

- Run `python -m scripts.maintenance.update_doc_auto_blocks` to refresh this report.
- Run `python -m scripts.checks.check_doc_freshness --all` for full enforcement.
