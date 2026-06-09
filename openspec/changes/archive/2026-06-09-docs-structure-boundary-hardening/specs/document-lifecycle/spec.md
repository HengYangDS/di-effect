# Delta for Document Lifecycle

---

## ADDED Requirements

### Requirement: Docs Source Structure Boundaries Stay Executable

Documentation source governance MUST keep authored docs, tracked reviewable projections, runtime
outputs, planning archive records, and canonical proof-entry guidance in one enforceable boundary
without adding parallel documentation topology authorities.

#### Scenario: empty documentation output roots fail structure validation

- GIVEN an empty output root such as `docs/_build/` exists under the docs source tree
- WHEN `di-effect docs check governance structure-boundaries` validates the repository
- THEN the check MUST fail even if that output root contains no files
- AND the diagnostic MUST direct documentation runtime artifacts to `var/artifacts/docs/`

#### Scenario: planning archive records keep sequence-prefixed filenames

- GIVEN a retained planning archive record lives below `docs/planning/archive/<series>/`
- WHEN `di-effect docs check governance structure-boundaries` validates the repository
- THEN the filename MUST use `<prefix>-<nnn>-<slug>.md`
- AND the prefix MUST be lowercase
- AND the sequence MUST be three digits
- AND direct files under `docs/planning/archive/` MUST remain invalid

#### Scenario: docs policy gates include structure-boundary validation

- GIVEN docs changes trigger the policy catalog
- WHEN `di-effect policy run --mode fast --working-tree-scope` evaluates docs steps
- THEN the docs structure-boundary check MUST be selected for docs-scoped changes
- AND its mode declaration MUST keep the gate available to fast, local, full, and scheduled policy
  modes without duplicating the mode list in parallel code

#### Scenario: onboarding test proof uses the repository command plane

- GIVEN onboarding guidance describes local Python proof
- WHEN it explains how to respond to repo-root `uv run pytest` failures
- THEN the guidance MUST treat that command as invalid root-surface evidence
- AND it MUST route focused, fast, and broad Python proof through `di-effect test run`
