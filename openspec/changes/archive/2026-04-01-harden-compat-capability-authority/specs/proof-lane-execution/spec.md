# Spec

______________________________________________________________________

## MODIFIED Requirements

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

#### Scenario: compatibility authority proof stays repo-wide in full mode

- GIVEN `scripts/checks/check_compat_capability_authority.py` runs inside
  `python -m scripts.run.run_policy --mode full`
- WHEN the lane materializes the governed full-mode policy steps
- THEN it MUST execute the check against its configured repo-wide scan roots
- AND it MUST NOT silently narrow that proof to changed-only files or one package-local scope
