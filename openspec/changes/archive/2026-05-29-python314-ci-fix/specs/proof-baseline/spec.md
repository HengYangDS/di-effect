## MODIFIED Requirements

### Requirement: Dependency Floors Match The Terminal Python Epoch

Repository dependency proof lanes MUST keep generated dependency manifests, package optional
dependency metadata, runtime descriptors, and locks synchronized for each direct dependency floor.

#### Scenario: optional dependency descriptor matches package metadata

- GIVEN a package optional dependency floor is advanced
- WHEN runtime or registry descriptors expose the same optional dependency
- THEN those descriptors MUST expose the same requirement string
- AND focused tests MUST fail when package metadata and descriptor floors drift apart
