## MODIFIED Requirements

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present pre-floor Python, runtime-floor, version-suffixed optional Pydantic support claims, retired typing-backport
guidance, retired typing-backport executable lane markers, retired control-plane session-conflict
alias markers, retired config-extension alias markers, or retired JSON config-section compatibility
markers as active authority.

#### Scenario: active docs cannot preserve retired runtime guidance

- GIVEN an active ADR, data-platform guide, blueprint, extraction corpus note, example, skill reference,
  package file, tool file, or githook surface contains a pre-floor Python support-window marker,
  runtime-floor support marker, or version-suffixed optional Pydantic support marker
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND maintainers MUST update the active surface to the current Python 3.12 epoch or move the fact
  into historical archive evidence

#### Scenario: historical records remain outside active residue authority

- GIVEN archived OpenSpec history or release history records contain pre-floor Python or Pydantic
  1 facts as historical evidence
- WHEN the residue-boundary proof scans active repository surfaces
- THEN the proof MUST NOT require rewriting archived or release-history records as current guidance
- AND active documentation MUST still fail if it repeats those facts as live support policy

#### Scenario: active CI guidance must use canonical optional Pydantic lanes

- GIVEN `.config/ci/` contains active hosted CI guidance, templates, scripts, emulators, or policy
  data
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST scan those CI surfaces for active epoch residue
- AND version-suffixed optional Pydantic, `optional-pydantic-versioned`, or Pydantic optional-family split identity claims MUST be reported before
  merge
- AND current CI guidance MUST describe terminal `optional-pydantic{,-profile}` lanes as Pydantic
  optional proof lanes

#### Scenario: active decision guidance cannot recommend retired typing backports

- GIVEN an active ADR template or accepted ADR recommends using `typing_extensions` as an admitted
  missing-surface typing backport
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND active decision guidance MUST direct authors to stdlib typing surfaces unless a new governed
  Python portability contract admits future typing-backport use

#### Scenario: active source cannot preserve retired typing-backport executable lanes

- GIVEN active package, tool, CI, githook, or active document surfaces introduce typing-backport
  dependency-lane markers such as `typing_backport_canonical_module`,
  `required_typing_backport_dependency`, or `uses_typing_extensions`
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those identifiers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired control-plane session aliases

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired
  shared-checkout session-conflict compatibility callable or its wrapper-only wording
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those identifiers only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired config extension aliases

- GIVEN active package, tool, CI, githook, or active document surfaces introduce the retired `.tml`
  config-extension alias
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep that extension literal only as forbidden-surface evidence

#### Scenario: active source cannot preserve retired JSON config-section compatibility

- GIVEN active package, tool, CI, githook, or active document surfaces introduce retired JSON
  config-section compatibility markers
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those markers only as forbidden-surface evidence
