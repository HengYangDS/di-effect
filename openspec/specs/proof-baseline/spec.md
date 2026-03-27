# Proof Baseline Specification

---

## Purpose

Baseline proof requirements such as tests, lint, builds, and coverage.

---

## Requirements

### Requirement: Test Coverage Threshold

The test suite MUST maintain a minimum coverage percentage as defined in `pyproject.toml` `[tool.coverage.report] fail_under`.

#### Scenario: Coverage regression

- GIVEN the current coverage is at or above the threshold
- WHEN a pull request reduces coverage below the threshold
- THEN the CI pipeline MUST fail

### Requirement: Pre-commit Gate

All committed files MUST pass the pre-commit hook chain before being accepted.

#### Scenario: Format violation

- GIVEN a Python file with trailing whitespace
- WHEN the developer runs `git commit`
- THEN the pre-commit hook rejects the commit
- AND the violation is reported with file and line number

### Requirement: Documentation Build

The Sphinx documentation site MUST build without errors.

#### Scenario: Broken cross-reference

- GIVEN a documentation file with an invalid internal link
- WHEN `sphinx-build` runs with `-W` (warnings as errors)
- THEN the build fails with a clear error message

### Requirement: Policy-Governed Helper Docstrings Stay Pydoclint-Compliant

Private helper functions in repository-governed modules MUST satisfy the active pydoclint contract when those modules are covered by policy lanes.

#### Scenario: Helper docstring misses required sections

- GIVEN a governed helper function without the required `Args` or `Returns` sections
- WHEN pydoclint runs in the policy lane
- THEN the violation MUST be reported
- AND the change MUST not be considered quality-complete until the docstring matches the lint contract

#### Scenario: Documentation-only compliance fix preserves behavior

- GIVEN a change that updates helper docstrings to satisfy pydoclint
- WHEN the runtime or unit tests execute after the edit
- THEN behavior MUST remain unchanged
- AND the quality lane passes without introducing new docstring violations

### Requirement: Artifact Path Defaults Use Shared Repository Contracts

Governed autonomy and opportunity workflows MUST use shared artifact-path defaults instead of ad hoc tracked literals.

#### Scenario: Policy inspects a migrated script

- GIVEN a script covered by the artifact-path defaults policy
- WHEN the policy gate scans its tracked defaults
- THEN the script MUST resolve artifact paths through the shared defaults contract
- AND tracked `var/artifacts/...` literals are reported as violations

### Requirement: Empty Tracked Baselines Retire Instead Of Persisting As Shell Files

The repository MUST retire tracked proof baseline artifacts and baseline-only governance surfaces
once the tracked baseline payload reaches zero live entries.

#### Scenario: tracked ty baseline reaches zero diagnostics

- GIVEN the tracked `ty` baseline contains zero diagnostics
- WHEN repository proof-baseline inputs are refreshed
- THEN the tracked baseline file and its baseline-only governance/reporting surfaces MUST be
  removed
- AND `ty` execution without a tracked baseline MUST treat all current diagnostics as live debt

#### Scenario: tracked vale baseline reaches zero alerts

- GIVEN the tracked `vale` baseline contains zero alerts
- WHEN the tracked proof-baseline artifacts are refreshed
- THEN the tracked baseline file MUST be removed
- AND Vale execution without a tracked baseline MUST compare against an empty baseline set

#### Scenario: tracked pydoclint baseline reaches zero findings

- GIVEN the repository no longer uses a tracked `pydoclint` baseline to suppress live findings
- WHEN proof-baseline docs and policy allowlists are refreshed
- THEN empty tracked pydoclint baseline artifacts MUST be removed
- AND the official runbook surface MUST stop advertising refresh flows for that retired baseline

#### Scenario: tracked section-governance trend baseline reaches zero regressions

- GIVEN the tracked section-governance trend baseline summary contains zero violating files and
  zero violations
- WHEN proof-baseline and governance-reporting surfaces are refreshed
- THEN the tracked `resources/locks/section-governance.baseline.json` file MUST be removed
- AND default policy/reporting flows MUST stop passing that baseline path just to preserve a zero
  shell
- AND explicit custom baseline paths MUST remain supported for manual regression comparison

### Requirement: Empty Exception Shells Retire Instead Of Persisting As Waiver Placeholders

The repository MUST retire tracked exception registries and exemption shell files once they no
longer carry active waiver entries.

#### Scenario: format exception registry carries zero active txt exceptions

- GIVEN `format_selection.toml` defines no explicit tracked `.txt` file exceptions
- WHEN proof-baseline policy artifacts are refreshed
- THEN the tracked `format_exceptions.toml` registry and its sidecar metadata MUST be removed
- AND a missing default format exception registry MUST mean no active format exceptions

#### Scenario: section governance exception registry carries zero active waivers

- GIVEN section-governance policy carries no active `[[exceptions]]` waivers
- WHEN section-governance policy surfaces are refreshed
- THEN the tracked `section_governance_exceptions.toml` registry and its sidecar metadata MUST be
  removed
- AND a missing default section-governance exception registry MUST mean no active waivers

#### Scenario: doc-size path exemption list carries zero live paths

- GIVEN the tracked doc-size path exemption list contains no live exemption paths
- WHEN documentation size governance artifacts are refreshed
- THEN the tracked `docs/.size_exemptions.txt` shell file MUST be removed
- AND doc-size checks without that file MUST treat path exemptions as an empty set
