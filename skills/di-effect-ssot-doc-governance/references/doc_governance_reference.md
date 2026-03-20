# SSOT Doc Governance Reference

## Document Type Decision

- `docs/ssot/**`: Normative SSOT. Enforce metadata, naming, registry, and SSOT checks.
- `rules/**`: Guidance and execution entrypoints. Keep linked to SSOT, avoid policy duplication.
- `docs/research/**`: Exploratory content. Keep non-normative and explicitly separated from SSOT.

### Common Validation Commands

```bash
# Full policy gate
python -m scripts.run.run_policy

# Changed-only policy gate
python -m scripts.run.run_policy --mode fast --changed-only

# Core SSOT checks
python -m scripts.checks.check_doc_anchors
python -m scripts.checks.check_doc_naming
python -m scripts.checks.check_doc_registry
python -m scripts.sync.update_design_doc_counts --check

# Fast doc checks
python -m scripts.run.run_doc_checks_fast

# Sync generated auto blocks (00_STATUS, etc.) when doc checks report drift
python -m scripts.maintenance.update_doc_auto_blocks

# Build docs
python -m scripts.run.run_docs
```

### Change-Type Matrix

| Change type                  | Required checks                                               | Optional reinforcement                  |
| ---------------------------- | ------------------------------------------------------------- | --------------------------------------- |
| Edit existing SSOT doc       | `check_doc_anchors`, `check_doc_naming`, `check_doc_registry` | `run_policy --mode fast --changed-only` |
| Add/remove SSOT docs         | Above + `update_design_doc_counts --check`                    | `run_policy --mode full`                |
| Update runbooks/docs indexes | `run_doc_checks_fast`                                         | `run_docs`                              |
| Rules docs update            | `run_doc_checks_fast`                                         | `run_policy --mode fast --changed-only` |

### Governance Rules

- Keep metadata and reference-map links current.
- Keep file naming consistent with local folder convention.
- Register new SSOT docs before cross-linking them in other pages.
- Avoid writing Sphinx/MyST directives in Markdown sources.
