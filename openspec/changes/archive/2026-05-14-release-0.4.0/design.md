# Design: release-0.4.0

---

## Context

`di-effect docs release bump 0.4.0` is the package-owned release train mutation surface. It updates
each package version, aligns internal dependency floors, and regenerates package requirements from
package metadata. `di-effect docs release prepare 0.4.0` is the package-owned release documentation
surface. It scaffolds release notes from the central Changelog and refreshes DocOS outputs.

The release cut should preserve the existing package topology and runtime behavior. The purpose is
to make release metadata and release documentation consistent, not to add a compatibility shell or a
new package boundary.

---

## Decisions

- Use `0.4.0` as the canonical semantic version and `v0.4.0` as the tag name.
- Keep all tracked packages on one release train version.
- Align internal package dependency floors to the same release train.
- Keep release history centralized under `docs/operations/release/`.
- Avoid building or publishing package artifacts as part of this source release commit; artifact
  build and publication remain governed by the release guide.

---

## Risks / Trade-offs

- This change touches many package metadata files but should be mechanically reviewable because all
  package versions and internal floors move to the same target.
- Release notes summarize the governance and operator-facing work since `0.3.1`; package-specific
  API migration stays explicit as "no runtime API migration required for callers already on
  `0.3.1`."
