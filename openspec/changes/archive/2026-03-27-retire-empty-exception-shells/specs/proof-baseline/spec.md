# Delta for Proof Baseline

______________________________________________________________________

## ADDED Requirements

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
