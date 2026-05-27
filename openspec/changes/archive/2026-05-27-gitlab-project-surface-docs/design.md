# Design: GitLab Project Surface Docs

---

## Boundary

The change uses existing owner surfaces rather than adding a parallel registry:

- root layout policy owns fixed repository root files;
- DocOS registry owns governed documents under `docs/`;
- release-history tooling owns the package release changelog path;
- GitLab Wiki is a provider projection.

This keeps SSOT local and tracked while satisfying GitLab's default project-surface discovery.

---

## Decisions

1. `CHANGELOG.md` and `CONTRIBUTING.md` become root canonical files. The old docs paths are removed
   instead of replaced with forwarding stubs because a stub would create a second navigable
   authority for the same subject.
1. DocOS generated artifacts are regenerated from the filesystem after the move. Registry entries
   for the retired docs paths disappear; release notes remain under `docs/operations/release/`.
1. Package release tooling imports the single package release-history path constant. Root changelog
   package links are repo-root-relative; release notes still render release-docs-relative package
   links.
1. Repo-root layout policy gains `required_project_surface_files`. This extends the existing
   parser-backed contract so project surfaces fail closed when missing.
1. Wiki content is written remotely as a short navigation page. The Wiki page links to tracked truth
   and does not introduce new normative text.

---

## Rejected Alternatives

- **Docs forwarding stubs**: rejected because they preserve duplicate authority and keep the docs
  naming exception alive.
- **Root files only in prose**: rejected because future deletion would not fail a mechanism gate.
- **Tracked Wiki mirror directory**: rejected because GitLab Wiki is a provider-owned Git surface,
  while tracked docs already own repository documentation truth.
