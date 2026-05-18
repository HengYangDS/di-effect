# Design: design-prep-resolution-ledger

---

## Fact Boundary

The retained `task/kernel-convergence-design-prep` worktree is historical evidence, not current
truth. Resolution decisions must be tracked in `dev` so the active queue can shrink without
rewriting or deleting the retained quarry.

---

## Resolution Model

Resolution entries live in `.config/tooling/repo/design_prep_resolutions.toml`.

Each entry includes:

- `path`
- `decision`
- `reason`
- `evidence`
- `resolved_by`
- `date`

Supported decisions:

| Decision            | Terminal disposition     |
| ------------------- | ------------------------ |
| `absorbed`          | `closed_absorbed`        |
| `rejected`          | `closed_rejected`        |
| `deferred_post_lts` | `deferred_post_lts`      |
| `manual_review`     | `manual_review_required` |

---

## Queue Effect

`design-prep-terminal` applies resolution decisions after the extraction ledger classification.
`design-prep-slices` consumes terminal output, so resolved `rejected` and `absorbed` paths naturally
drop out of the default active queue.

Resolution reports remain read-only. They summarize configured decisions, detect duplicate paths,
and identify entries that no longer match any retained design-prep ledger path.
