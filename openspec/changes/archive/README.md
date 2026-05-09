# Changes Archive

Canonical archived changes live as folder-based change snapshots under
[`openspec/changes/archive/`](./) (`openspec/changes/archive/<date-slug>/`).

Rules:

- use official `openspec archive <slug>` as the lifecycle authority for new archives;
- run `di-effect repo openspec archive-layout --check` after official archive when you also need
  repo-local archive-shape evidence;
- keep the top-level [`archive/`](./) (`archive/<date-slug>/`) directory as the canonical unit;
- remove historical monthly bucket files and directories after normalization;
- materialize or synchronize canonical `tasks.md` status blocks so archived changes read as archived
  and complete;
- rename noncanonical archive folders into the canonical `YYYY-MM-DD-slug` shape when the date can
  be inferred from the folder name or archive metadata;
- rewrite stale historical active spec paths, historical active change paths, and historical
  decision references to the current canonical paths;
- deduplicate stale `Spec Delta` bullets when historical path rewrites collapse multiple historical
  references onto one current canonical spec path;
- do not place active work items in this directory;
- do not recreate the removed active subdirectory under [`openspec/changes/`](../README.md).

Historical note:

- some archived `proposal.md` files preserve historical frontmatter review status (`draft`,
  `in_review`, `accepted`) from the pre-normalization workflow;
- archive lifecycle is represented by directory placement plus `tasks.md` `State: archived`, not by
  adding extra archive status folders under [`openspec/`](../../);
- archived capability labels are historical evidence, but the live taxonomy is always defined by
  [`openspec/specs/`](../../specs/README.md) (`openspec/specs/<capability>/spec.md`) and any sibling
  live boundary docs.

Use `di-effect repo openspec archive-layout` to plan or apply full archive cleanup of historical
flat notes, residual bucket redirects, missing canonical archive tasks, and stale archive-local path
references.

Use `di-effect repo openspec official archive <slug> --yes` when the goal is normal closeout of a
fresh active change, then run `di-effect repo openspec archive-layout --check`.
