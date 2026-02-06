# SSOT Snapshot Notice

This directory contains a snapshot of the final design SSOT imported from
`quant-utils-base`. Internal references may still mention the original
`.aiassistant/design-analysis/final/...` paths. Treat those references as
local to this directory in this monorepo.

## Sync

This snapshot is refreshed in the source repository. In this repo, use the
validation tools below to verify the snapshot state:

```bash
python scripts/checks/check_doc_anchors.py
python scripts/checks/check_doc_naming.py
python scripts/checks/check_doc_registry.py
python scripts/checks/check_mermaid_label_len.py --root docs/ssot --max-len 18
python scripts/checks/check_superseded_adr_refs.py
python scripts/sync/update_design_doc_counts.py
python scripts/checks/check_version_history.py
python scripts/checks/check_no_cjk.py
python scripts/checks/validate_architecture.py
```
