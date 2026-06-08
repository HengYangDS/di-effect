# Design: openspec-archive-layout-normalization

## Context

The archive-layout check already reports a normalized target for archive directories with redundant
compact date slug segments. The missing piece is owner-backed mutation for existing archive history.

---

## Decision

`di-effect repo openspec archive-layout --apply` will reuse `canonical_archive_dir_name()` for every
canonical-looking archive child and rename the directory when the helper returns a different name.
The command will not overwrite an existing target path; any unresolved conflict remains visible to
`--check`.

The same validation pass exposed that docs changed-only policy disabled most docs checks when no
docs Markdown targets existed, but omitted semantic reference-label validation from that disabled
set. The policy step builder will disable that step with the rest of the docs checks so empty docs
scope cannot widen to a full docs scan.

---

## Boundaries

- Directory-name normalization remains in the archive-layout owner.
- Canonical name derivation remains in `archive_identity.py`.
- Module dependency ownership keeps `archive_identity.py` in the existing OpenSpec spec core scope,
  and archive-layout CLI continues to depend on that core scope.
- Docs changed-only scoping remains in the policy step builder; the reference-label runtime keeps
  its default full-scan behavior when invoked without explicit changed-only policy context.
- The change does not add alias directories, forwarding paths, or compatibility shells.

---

## Proof

Focused proof covers the rename helper through unit tests. Repo-level proof covers archive-layout
check, OpenSpec validation, docs fast checks, and policy fast checks.
