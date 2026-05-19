# Design: promotion-readiness-preflight-closure

## Context

The existing promotion-readiness payload front-loads generated-artifact drift, OpenSpec state,
workspace cleanliness, and changed tests. The latest closeout still required strict-push repair
because two late gates were not in the readiness graph: changed-scope Markdown format and
module-dependency contracts. Local task worktrees also repeatedly attempted host-env setup even when
the primary checkout already had an import-ready canonical pixi environment.

## Approach

Promotion-readiness remains a read-only projection. It adds two command-plane gates:

- `di-effect docs check quality markdown-format --cache <changed markdown paths>`
- `di-effect repo check dependencies module-contracts --changed-only`

The root `di-effect` entrypoint keeps current checkout env preference first. If that env is absent
and the checkout is a linked task worktree, it discovers the primary `dev` worktree and reuses its
pixi Python only when that interpreter is already import-ready for the current checkout's
`PYTHONPATH`. A stale or incomplete shared env fails closed with an explicit remediation instead of
mutating the shared env through the task worktree.

## Risks

- A changed-only module-dependency gate may fall back to a full scan when path selection is unsafe;
  this is already the contract of the existing module-dependency CLI.
- Shared primary Python reuse depends on a healthy primary host env. The fallback is explicit: run
  `di-effect env apply` from the primary checkout.
