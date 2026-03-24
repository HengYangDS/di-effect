# Changes Archive

Canonical archived changes live as folder-based change snapshots under
`openspec/changes/archive/<date-slug>/`.

Rules:

- use `openspec archive <slug>` for new archives;
- keep the top-level `archive/<date-slug>/` directory as the canonical unit;
- remove legacy monthly bucket files and directories after normalization;
- materialize a canonical `tasks.md` for migrated legacy archives when the original flat note did
  not preserve structured task artifacts;
- do not place active work items in this directory.
- do not create `openspec/changes/active/`.

Use `python -m scripts.maintenance.normalize_openspec_archive_layout` to plan or apply full archive
cleanup of legacy flat notes, residual bucket redirects, and missing canonical archive tasks.
