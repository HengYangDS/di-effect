# Proof Lane Execution Specification Delta

______________________________________________________________________

## ADDED Requirements

### Requirement: Proof Checks Reuse Single-Pass File Inventories Without Narrowing Scope

Proof-lane checks MUST reuse one prepared repo-relative file inventory, one single-pass text scan,
or one archive snapshot across fast and full policy modes when the acceleration preserves the
existing candidate scope, allowed-file exemptions, and emitted finding set.

#### Scenario: config-layout literal checks reuse one Python-source inventory

- GIVEN `scripts/checks/check_config_layout.py` runs in a proof lane
- WHEN it validates runtime-env path literals and governed artifact path literals
- THEN it MUST scan each candidate Python file at most once per invocation for those literal
  families
- AND it MUST still enforce every literal-policy family against the same candidate set and
  allowed-file exemptions

#### Scenario: section-governance reuses normalized repo-relative candidates

- GIVEN `scripts/checks/check_section_governance.py` runs in changed-only or full-scan mode
- WHEN it resolves tracked candidates before policy filtering
- THEN it MUST reuse one normalized repo-relative candidate inventory instead of repeatedly
  realpath-normalizing the same files for unchanged decisions
- AND it MUST still evaluate every candidate file selected by the governance policy

#### Scenario: OpenSpec archive layout planning reuses one archive snapshot

- GIVEN `python -m scripts.maintenance.normalize_openspec_archive_layout --check` runs in a proof
  lane
- WHEN it plans migrations, task synchronization, reference rewrites, redirect cleanup, bucket
  cleanup, and archive-directory renames
- THEN it MUST reuse one read-only archive snapshot rather than rescanning archive markdown
  separately per subplanner
- AND it MUST preserve the same cleanup verdict and planned actions
