# Proof Lane Execution Specification Delta

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Policy Runtime Propagates Resolved Changed Scope to Nested Checks

The repository MUST propagate the exact changed-only scope resolved by `run_policy` to nested checks
that consume the shared changed-files manifest contract, whether they resolve that scope through
`git_changed_files(root, base=None, head=None)` or through the manifest env itself, and MUST clear
inherited manifest scope when the active policy run requires repo-wide validation.

#### Scenario: SSOT metadata check reuses the resolved changed scope

- GIVEN a changed-only proof lane materializes a concrete changed-file scope
- AND [`scripts/checks/check_ssot_metadata.py`](../../../../../../scripts/checks/check_ssot_metadata.py)
  runs without explicit markdown paths and without `--all`
- WHEN the checker resolves its targets
- THEN it MUST scan only changed governed SSOT markdown files
- AND it MUST ignore changed non-SSOT paths outside that governed markdown surface

### Requirement: Full Policy Mode Preserves Governed Full-Scan Semantics

The repository MUST preserve repo-wide semantics when it runs
`python -m scripts.run.run_policy --mode full`; every governed proof-lane step whose normative
contract is repo-wide MUST execute with repo-wide scope and MUST NOT silently degrade to
changed-only semantics.

#### Scenario: SSOT metadata root fallback becomes explicit advisory full scan

- GIVEN a repo-wide or catalog-style doc proof plan only has broad SSOT root targets rather than
  explicit markdown files
- WHEN it materializes the SSOT metadata step command
- THEN the lane MUST call `python -m scripts.checks.check_ssot_metadata --all`
- AND advisory full-scan planning MAY add `--warn-only` without redefining changed-only behavior

#### Scenario: changed-scope doc proof keeps explicit markdown targets

- GIVEN a changed-only doc proof plan resolves explicit governed SSOT markdown files
- WHEN it materializes the SSOT metadata step command
- THEN the lane MUST pass those markdown paths directly to the checker
- AND it MUST NOT replace that concrete changed scope with `--all`
