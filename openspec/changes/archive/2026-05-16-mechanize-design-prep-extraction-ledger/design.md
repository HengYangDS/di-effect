# Design: mechanize-design-prep-extraction-ledger

---

## Fact Boundary

Current `dev` retains `task/kernel-convergence-design-prep` as an intentionally dirty worktree. The
latest coordination status treats it as monitor-only. Prior archived designs state that design-prep
is target-design quarry, not a merge unit, and that P312 selections remain outside the current py36+
LTS epoch.

The visible design-prep dirty state has 1389 paths: 581 modified, 381 added, and 427 deleted. The
largest top-level groups are `docs`, `packages`, `scripts`, `tests`, `openspec`, `.config`,
`skills`, and `rules`.

---

## Design

The ledger is a read-only classifier over dirty design-prep paths:

1. Locate `task/kernel-convergence-design-prep` from `git worktree list --porcelain`, unless the
   operator passes an explicit `--design-prep-root`.
1. Read `git status --short` from that worktree.
1. Compare each dirty path's current filesystem state with the primary checkout.
1. Assign one primary classification:

   - `absorbed_in_dev`: content/state already matches current `dev`;
   - `post_lts_deferred`: path or sampled content references P312/Python 3.12 target stack signals;
   - `useful_design_fact`: documentation, OpenSpec, rule, skill, or metadata material worth mining;
   - `py36_compatible_candidate`: code/test/tooling material that is not classified as post-LTS;
   - `obsolete_or_rejected`: design-prep deletion candidates not already absent from `dev`;
   - `requires_review`: anything not safely classified.

1. Emit full counts plus bounded entries to
   `var/artifacts/coordination/design_prep_extraction.json`.

The runtime does not mutate worktrees, branches, OpenSpec state, or design-prep files. It only
materializes a report for future task selection and absorption planning.

---

## Risks

- Heuristic classification can be wrong. The ledger therefore uses advisory labels and keeps path,
  status, top-level owner, extension, and `requires_openspec` flags visible.
- Full content scanning could be expensive. The implementation samples text content and always keeps
  CLI output summarized.
