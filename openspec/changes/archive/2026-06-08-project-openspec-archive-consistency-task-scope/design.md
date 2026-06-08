# Design: OpenSpec Archive Consistency Task Scope

---

## Context

`live-spec-diff` derives changed paths from the current checkout. On a task branch this represents
the task surface. On primary `dev`, the upstream comparison can include many local commits and their
archived deltas, which is too broad for task-local archive semantic consistency.

---

## Decisions

### Gate archive semantic consistency by branch role

The CLI enables changed archived delta semantic consistency when `git_head_branch(root)` starts with
`task/`. Other branches still pass archive delta paths into live spec scope matching, but they do
not run the archive semantic consistency sub-check.

### Keep collector defaults testable

`collect_live_spec_diff_issues` keeps archive consistency enabled by default. The CLI chooses the
runtime flag, while focused tests can exercise the collector directly without constructing a Git
branch.

---

## Consequences

- Task closeout retains the intended `--skip-specs` safety check.
- Primary `dev` validation remains usable when local history contains unrelated archived deltas.
- The branch-role distinction remains in the CLI boundary rather than in archive parsing.
