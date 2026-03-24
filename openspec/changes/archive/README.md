# Changes Archive

Canonical archived changes live as folder-based change snapshots under
`openspec/changes/archive/<date-slug>/`.

Rules:

- use `openspec archive <slug>` for new archives;
- keep the top-level `archive/<date-slug>/` directory as the canonical unit;
- preserve legacy flat `*.md` files only as stable-path compatibility pointers while they are
  normalized into folder-based snapshots;
- do not place active work items in this directory.
- do not create `openspec/changes/active/`.

Use `python -m scripts.maintenance.normalize_openspec_archive_layout` to plan normalization of
legacy flat archive notes.
