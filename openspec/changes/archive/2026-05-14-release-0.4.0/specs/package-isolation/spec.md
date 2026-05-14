# Delta for package-isolation

---

## ADDED Requirements

### Requirement: Release Train Metadata Advances Atomically

Tracked package release metadata MUST advance as one release train. A release version bump MUST keep
the repo-root tooling version, all package versions, internal package dependency floors, generated
package requirements, central Changelog, release notes, release hub, and generated DocOS release
indexes aligned to the same semantic version.

#### Scenario: package versions and dependency floors align

- GIVEN maintainers cut release `X.Y.Z`
- WHEN release metadata is updated
- THEN the repo-root tooling version MUST be `X.Y.Z`
- AND each tracked package version MUST be `X.Y.Z`
- AND internal package dependency floors MUST be aligned to `>=X.Y.Z`
- AND package requirements generated from package metadata MUST reflect those floors

#### Scenario: release history surfaces align

- GIVEN maintainers cut release `X.Y.Z`
- WHEN release documentation is prepared
- THEN `docs/operations/release/CHANGELOG.md` MUST include the `X.Y.Z` release section
- AND `docs/operations/release/release-notes-vX.Y.Z.md` MUST exist
- AND the release hub and generated DocOS catalog surfaces MUST include the release notes
