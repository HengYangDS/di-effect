# Proof Baseline Specification

---

## Purpose

Baseline proof requirements such as tests, lint, builds, and coverage.

---

## Requirements

### Requirement: Test Coverage Threshold

The test suite MUST maintain a minimum coverage percentage as defined in
[`pyproject.toml`](../../../pyproject.toml) `[tool.coverage.report] fail_under`.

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

#### Scenario: tracked doc-format baseline reaches zero issues

- GIVEN the repository no longer carries a tracked `doc_format` baseline file for known formatting
  debt
- WHEN proof-baseline policy surfaces are refreshed
- THEN the default `doc_format` policy MUST stop advertising a baseline path just to preserve a
  zero shell
- AND doc-format checks without an explicit baseline path MUST treat the baseline set as empty
- AND explicit custom baseline paths MUST remain supported and MUST fail fast when the path is
  missing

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

### Requirement: Semantic Identifier Review Enforces Compatibility Shim Retirement Metadata

The semantic identifier review gate MUST fail compatibility-surface naming exceptions that lose
canonical retirement metadata or active change linkage.

#### Scenario: linked active change is missing

- GIVEN a compatibility-surface exception remains in semantic identifier review policy
- WHEN the referenced `change_slug` no longer exists under `openspec/changes/`
- THEN the semantic identifier review gate MUST fail
- AND maintainers MUST restore or replace the active retirement change before the shim stays allowed

#### Scenario: public notice drifts from retirement metadata

- GIVEN a compatibility-surface exception declares a legacy import, canonical import, and sunset
- WHEN the referenced migration notice omits any of those fragments
- THEN the semantic identifier review gate MUST fail
- AND the shim MUST not continue as an approved naming exception

#### Scenario: deprecated compatibility import reappears outside the semantic allowlist

- GIVEN a compatibility-surface row records the deprecated legacy module plus any temporary
  `allowed_legacy_import_paths`
- WHEN docs, examples, or Python source surfaces import that legacy module from a path outside the
  allowlist
- THEN the public import contract gate MUST fail
- AND the failure MUST recommend the canonical module import instead

#### Scenario: allowlisted legacy-import path becomes stale

- GIVEN a compatibility-surface row still carries an `allowed_legacy_import_paths` entry
- WHEN that allowlisted path no longer imports the legacy compatibility module
- THEN the public import contract gate MUST fail
- AND maintainers MUST delete the stale allowlist entry instead of preserving dead exception state

### Requirement: Proof Lanes Retire Recurring Hygiene Residue

Tracked files touched by proof-baseline hooks MUST be stored in their canonical encoding,
formatting, and docstring state so repeated proof runs do not create avoidable workspace drift.

#### Scenario: archived OpenSpec markdown still carries UTF-8 BOM residue

- GIVEN a tracked archived change Markdown file remains part of repository history
- WHEN the proof-baseline formatting hooks evaluate that file
- THEN the canonical stored form MUST be UTF-8 without BOM
- AND the repository MUST not rely on repeated CI autofixes to remove that residue every run

#### Scenario: helper docstring compliance cleanup preserves behavior

- GIVEN a governed helper module is updated only to satisfy lint, formatter, or docstring policy
- WHEN maintainers refresh that tracked source
- THEN runtime behavior and public API semantics MUST remain unchanged
- AND the proof-baseline lane MUST observe the cleaned source instead of reintroducing the same
  hygiene drift on subsequent runs

### Requirement: Quality Inventory Coverage Resolves Through Canonical Proof Entry Points

The quality tooling inventory MUST converge to zero uncovered scripts by modeling coverage through
canonical policy steps, tracked justfile entrypoints, and compatibility wrappers that delegate to
already-covered proof lanes.

#### Scenario: compatibility wrapper delegates to canonical checks

- GIVEN a compatibility wrapper script delegates only to canonical proof checks
- WHEN the quality tooling inventory is regenerated
- THEN the wrapper MUST count as covered once all canonical targets are covered
- AND the inventory MUST not require an uncovered allowlist entry for that wrapper

#### Scenario: documented run entrypoint is published as a tracked proof lane

- GIVEN a tracked `scripts/run/` entrypoint is documented for operator use
- WHEN maintainers publish it through the tracked justfile surface
- THEN the quality tooling inventory MUST count that run entrypoint as covered
- AND uncovered run counts MUST converge to zero without exception groups
