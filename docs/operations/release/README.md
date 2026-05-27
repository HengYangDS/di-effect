---
Status: stable
Date: 2026-04-14
---

# Release Hub

- **Status**: Active
- **Last Updated**: 2026-05-14

This directory hosts release artifacts and publishing guides for di-effect. The project-level
[CHANGELOG.md](../../../CHANGELOG.md) is the only release-history surface. Package roots do not keep
their own release-history-like files (`CHANGELOG.md`, `HISTORY.md`, `NEWS.md`, `RELEASE_HISTORY.md`,
and similar). Package READMEs should link here and to the root changelog instead of keeping local
release logs or forwarding stubs.

Scan the `Package impact summary` block in [CHANGELOG.md](../../../CHANGELOG.md) or the versioned
release notes first when you need package-scoped release context quickly.

## Contents

- [CHANGELOG.md](../../../CHANGELOG.md): cumulative changes (Unreleased -> tagged releases); the
  only release-history surface for the monorepo and its packages. Each active entry begins with a
  `Package impact summary` block for package-level scanning.
- Versioned release notes (`release-notes-v<semver>.md`; current example
  [release-notes-v0.4.0.md](release-notes-v0.4.0.md)): per-release narrative documents that also
  start with a `Package impact summary` block. The release contract scans every file matching this
  pattern.
- [gitlab-release-guide.md](gitlab-release-guide.md): step-by-step release creation.

---

## Release Flow (Quick)

1. Run `di-effect docs release bump <version-or-part>` before release prep. This is the canonical
   release-train aligner: it updates tracked package `project.version` fields, realigns internal
   `di-effect-*>=X.Y.Z` dependency floors, and regenerates affected `packages/*/requirements.txt`
   files from `project.dependencies`. Pass an explicit semantic version when the release number is
   already decided, or use `patch`, `minor`, or `major` to increment from the canonical
   `di-effect-core` package version. By default this also mirrors the chosen release version into
   the repo-root [`pyproject.toml`](../../../pyproject.toml) tooling surface.
1. Update [CHANGELOG.md](../../../CHANGELOG.md) and run `di-effect docs release prepare <semver>`.
   This is the canonical local release-prep entrypoint: it scaffolds `release-notes-v<semver>.md`
   from the matching changelog section, builds canonical package artifacts, reruns the release
   deployment contract, and lints the release docs. Under the hood it invokes
   `di-effect repo package build` and refreshes `var/artifacts/packages/`. If you only need to
   reseed the draft release-notes file, run `di-effect docs release scaffold <semver>` directly.
1. Complete the placeholders in `release-notes-v<semver>.md`, then rerun broader policy + tests
   ([RUN-01](../../guides/reference/runbook-registry.md#policy--quality-gates),
   [RUN-10](../../guides/reference/runbook-registry.md#tests)).
1. Verify the manifest under `var/artifacts/packages/build_manifest.json` when release packaging is
   part of the sign-off surface.
1. Tag the release and follow [gitlab-release-guide.md](gitlab-release-guide.md).

`di-effect repo package requirements` remains available for standalone requirements regeneration,
but a normal release cut should not need it separately after `di-effect docs release bump`.

---

## References

- [Onboarding Contribution Guide](../../../CONTRIBUTING.md)
- [Docs Portal](../../portal/README.md)
