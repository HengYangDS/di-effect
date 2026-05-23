# Knowledge Surface Governance Reference

---

## Document Type Decision

- `docs/**`: Normative SSOT. Enforce metadata, naming, registry, and SSOT checks.
- `rules/**`: Guidance and execution entrypoints. Keep linked to SSOT, avoid policy duplication.
- `docs/studies/**`: Exploratory content. Keep non-normative and explicitly separated from SSOT.

### Common Validation Commands

Verify command availability before using a lane as evidence:

```bash
di-effect docs check governance naming --help
di-effect docs check governance registry-validation --help
di-effect docs sync design-doc-counts --help
di-effect docs check fast --help
di-effect docs auto-blocks --help
```

If fast/content/auto-block commands fail to import, record the command-plane blocker and use the
reachable governance commands below for the doc slice.

```bash
# Full cached policy gate
di-effect policy run --profile full-cached

# Changed-only cached policy gate
di-effect policy run --profile fast-cached --working-tree-scope

# Core reachable SSOT checks
di-effect docs check governance naming
di-effect docs check governance registry-validation
di-effect docs sync design-doc-counts --check

# Content/fast/auto-block lanes; use only when --help imports cleanly
di-effect docs check content doc-anchors
di-effect docs check fast
di-effect docs auto-blocks

# Build docs
di-effect docs build
```

### Change-Type Matrix

| Change type                  | Required checks                                                                                                                                                         | Optional reinforcement                                            |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------- |
| Edit existing SSOT doc       | `di-effect docs check governance naming`, `di-effect docs check governance registry-validation`, plus `di-effect docs check content doc-anchors` only when import-clean | `di-effect policy run --profile fast-cached --working-tree-scope` |
| Add/remove SSOT docs         | Above + `di-effect docs sync design-doc-counts --check`                                                                                                                 | `di-effect policy run --profile full-cached`                      |
| Update runbooks/docs indexes | `di-effect docs check fast` if import-clean; otherwise governance naming + registry validation                                                                          | `di-effect docs build`                                            |
| Rules docs update            | `di-effect docs check fast` if import-clean; otherwise governance naming + registry validation                                                                          | `di-effect policy run --profile fast-cached --working-tree-scope` |

### Governance Rules

- Keep metadata and reference-map links current.
- Keep file naming consistent with local folder convention.
- Register new SSOT docs before cross-linking them in other pages.
- Avoid writing Sphinx/MyST directives in Markdown sources.
- Do not cite a docs command as validation if its module import failed before the check started.
