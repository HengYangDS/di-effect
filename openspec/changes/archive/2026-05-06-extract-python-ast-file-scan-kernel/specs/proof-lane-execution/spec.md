# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Python AST Proof Lanes Reuse One File-Scan Runtime Kernel

Filesystem-backed Python proof lanes that scan many modules MUST be able to derive repo-relative
path iteration, AST parsing, and normalized parse-error collection from one shared runtime helper
while preserving their stable CLI entrypoints and proof semantics.

#### Scenario: mapping-helper and TOML parser checks reuse one runtime kernel

- GIVEN repository proof checks need to scan Python modules and parse them into `ast`
- WHEN `check_mapping_helper_usage.py` or TOML-parser helper enforcement runs
- THEN they MAY reuse one shared Python AST file-scan runtime helper for path iteration, source
  loading, AST parsing, and `parse error:` diagnostics
- AND their existing proof entrypoints and issue wording MUST remain semantically equivalent to the
  pre-extraction behavior
