# Design: close-design-prep-terminal-absorption

---

## Fact Boundary

Current `dev` is clean and aligned with `origin/dev`. `audit-closeout` is clear except for the
locked retained `task/kernel-convergence-design-prep` worktree. The design-prep extraction ledger
classifies 1389 dirty paths: 399 already absorbed in `dev`, 377 useful design facts, 274 current
py36-compatible candidates, 311 post-LTS/P312 deferred paths, and 28 obsolete or rejected deletion
candidates.

The repo already has live specs requiring conservative worktree-residue cleanup, but the
`di-effect repo cleanup worktree-residue` command is not implemented. Coordination status has
therefore repeatedly surfaced an empty non-Git sibling directory as residue.

---

## Design

### Terminal Absorption Account

The terminal account converts the extraction ledger into disposition buckets:

- `absorbed_in_dev` -> closed, no further absorption.
- `obsolete_or_rejected` -> closed as rejected/deletion candidate.
- `post_lts_deferred` -> deferred into the P312/post-LTS pack, not executable in LTS.
- `useful_design_fact` -> mined into tracked fact summary and future small OpenSpec candidates.
- `py36_compatible_candidate` -> queued for current-LTS implementation slices requiring OpenSpec.

This does not claim every candidate has been implemented. It closes the unbounded quarry problem by
making every path accountable and by separating "current fact", "candidate", and "deferred target".

### Worktree Residue Cleanup

The cleanup command audits repo-named sibling directories:

- registered worktrees are `protected`;
- unregistered Git checkouts are `review`;
- empty non-Git directories are `safe_to_delete`;
- other non-Git directories are `review`.

`--apply` removes only `safe_to_delete` entries. The command writes a JSON report and remains
dry-run by default.

### Design-Prep Retirement Boundary

The retained worktree is retire-able only after:

1. terminal account report exists;
1. useful facts and py36 candidates are either absorbed or queued;
1. P312 material is deferred and non-executable;
1. dirty worktree state is preserved before deletion.

This change completes the account and cleanup mechanisms. Actual dirty worktree deletion remains a
separate explicit preservation/retirement action, not an implicit side effect.
