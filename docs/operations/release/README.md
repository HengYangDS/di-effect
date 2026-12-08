---
Status: stable
Date: 2026-04-14
subject: di-effect:docs:operations:release
role: index
state: canonical
relations:
  part_of: ../../README.md
---

# Release Hub

The release notes of each version of di-effect, and the facts that hold for every release.

## Release Notes

- [Release notes 0.5.0](release-notes-v0.5.0.md)
- [Release notes 0.4.0](release-notes-v0.4.0.md)
- [Release notes 0.3.1](release-notes-v0.3.1.md)
- [Release notes 0.3.0](release-notes-v0.3.0.md)

The root [CHANGELOG.md](../../../CHANGELOG.md) is the only changelog. It has one section for each
version and one for the unreleased changes. No package keeps a changelog of its own.

## What Holds For Every Release

- **One version.** The nine packages share one version, the content of
  [`VERSION`](../../../VERSION). Each package manifest reads its version from that file, and each
  built package requires every di-effect package it depends on at that version or later: the
  hatchling hook `packages/di-effect-core/hatch_build.py`, which every manifest names, writes the
  floor when the package is built. `tests/unit/di_effect_core/test_package_versions.py` checks both.
- **One release per version.** A version has one release, created from the tag of that version. The
  tag is `v` followed by the version, for example `v0.4.0`.
- **Title.** The release is titled `di-effect v<version> - <release title>`.
- **Notes.** The release carries the notes of its version, the page `release-notes-v<version>.md`
  of this directory, and `CHANGELOG.md` has a section for the version. The requirement "Release
  Train Metadata Advances Atomically" in the
  [package isolation spec](../../../openspec/specs/package-isolation/spec.md) states both.
- **Assets.** The release carries the wheel and the source distribution of each of the nine
  packages.
- **Acceptance.** A release is accepted when its built wheels install into a clean environment on
  Python 3.14, the range `>=3.14,<3.15`, and the packages import and the `di-effect` console script runs from
  that environment. An import from a checkout is not that acceptance.

## Building

Each package manifest declares `hatchling` as its build backend, with a wheel target and a source
distribution target that both include the root `LICENSE` and `NOTICE`. `noxfile.py` and the mise
tasks define no build step and no release step.

ETHOS lands a change and publishes a release; [CONTRIBUTING.md](../../../CONTRIBUTING.md) says where
its rules are.

Back: [Documentation](../../README.md)
