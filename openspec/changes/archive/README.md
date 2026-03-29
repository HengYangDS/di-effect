# Changes Archive

Canonical archived changes live as folder-based change snapshots under
[`openspec/changes/archive/`](./) (`openspec/changes/archive/<date-slug>/`).

Rules:

- use official `openspec archive <slug>` as the lifecycle authority for new archives;
- prefer `python -m scripts.maintenance.archive_openspec_change <slug> --yes` when you also
  need repo-local canonical closeout in one step;

- keep the top-level [`archive/`](./) (`archive/<date-slug>/`) directory as the canonical unit;
- remove legacy monthly bucket files and directories after normalization;
- materialize or synchronize canonical `tasks.md` status blocks so archived changes read as
  archived and complete;

- rename noncanonical archive folders into the canonical `YYYY-MM-DD-slug` shape when the date can
  be inferred from the folder name or archive metadata;

- rewrite stale legacy active spec paths, legacy active change paths, and legacy
  decision references to the current canonical paths;

- deduplicate stale `Spec Delta` bullets when legacy path rewrites collapse multiple historical
  references onto one current canonical spec path;

- do not place active work items in this directory;
- do not recreate the removed active subdirectory under
  [`openspec/changes/`](../README.md).

Historical note:

- some archived `proposal.md` files preserve legacy frontmatter review status (`draft`,
  `in_review`, `accepted`) from the pre-normalization workflow;

- archive lifecycle is represented by directory placement plus `tasks.md` `State: archived`, not by
  adding extra archive status folders under [`openspec/`](../../);

- archived capability labels are historical evidence, but the live taxonomy is always defined by
  [`openspec/specs/`](../../specs/README.md) (`openspec/specs/<capability>/spec.md`) and any
  sibling live boundary docs.

Use `python -m scripts.maintenance.normalize_openspec_archive_layout` to plan or apply full archive
cleanup of legacy flat notes, residual bucket redirects, missing canonical archive tasks, and
stale archive-local path references.

Use `python -m scripts.maintenance.archive_openspec_change <slug> --yes` when the goal is not
legacy repair but normal closeout of a fresh active change: it shells through official
`openspec archive` first and then reuses the same cleanup routines.
