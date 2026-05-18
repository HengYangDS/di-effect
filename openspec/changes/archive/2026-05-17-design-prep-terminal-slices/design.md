# Design: design-prep-terminal-slices

---

## Fact Boundary

`design-prep-terminal` reports 1389 accounted paths. The useful current-LTS queues are
`queued_design_fact` and `queued_py36_candidate`; `deferred_post_lts` is future-epoch evidence;
closed dispositions are not active work.

---

## Slice Model

The slice report groups terminal entries by:

1. `disposition`
1. `top_level`
1. `requires_openspec`

Each slice receives a deterministic id:

`design-prep/<disposition>/<top-level>/<openspec|no-openspec>`

Each slice includes:

- `count`
- `requires_openspec_count`
- bounded `path_preview`
- `omitted_path_count`
- `action`
- `current_lts_actionable`

Default output excludes `closed_absorbed` and `closed_rejected`. `--include-closed` restores them
for audit.

---

## Action Mapping

| Disposition              | Action                       | Current LTS actionable |
| ------------------------ | ---------------------------- | ---------------------- |
| `queued_design_fact`     | `open_design_fact_slice`     | yes                    |
| `queued_py36_candidate`  | `open_py36_candidate_slice`  | yes                    |
| `manual_review_required` | `manual_review_before_slice` | no                     |
| `deferred_post_lts`      | `defer_to_post_lts_pack`     | no                     |
| `closed_absorbed`        | `closed_no_action`           | no                     |
| `closed_rejected`        | `closed_no_action`           | no                     |

The command recommends only current-LTS actionable slices by default.
