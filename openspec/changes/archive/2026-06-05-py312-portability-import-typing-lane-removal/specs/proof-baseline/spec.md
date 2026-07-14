## MODIFIED Requirements

### Requirement: Python Runtime Import Governance Rejects Compatibility Wrappers

Repo-local Python runtime proof gates MUST reject removed compatibility namespaces and MUST allow
Python 3.12 stdlib APIs and explicitly declared third-party dependencies to be imported directly by
their owning packages.

#### Scenario: portability import gate has no retired typing dependency lane

- GIVEN a governed Python source imports `typing_extensions`
- WHEN the portability import proof gate scans source, renders failures, or computes cache state
- THEN the proof MUST treat the source as a direct import violation
- AND declaring or removing a package `typing-extensions` dependency MUST NOT affect
  portability-import acceptance, reporting, fingerprints, or preflight repo-state scope

### Requirement: Active Epoch Residue Fails Full-Scope Proof

The residue-boundary proof MUST scan active repository guidance and fail closed when current
surfaces present pre-floor Python, runtime-floor, version-suffixed optional Pydantic support claims,
retired typing-backport guidance, or retired typing-backport executable lane markers as active
authority.

#### Scenario: active source cannot preserve retired typing-backport executable lanes

- GIVEN active package, tool, CI, githook, or active document surfaces introduce typing-backport
  dependency-lane markers such as `typing_backport_canonical_module`,
  `required_typing_backport_dependency`, or `uses_typing_extensions`
- WHEN `di-effect repo check governance residue-boundary --full-scope` runs
- THEN the proof MUST fail with the concrete path and line
- AND negative tests MAY keep those identifiers only as forbidden-surface evidence
