# Getting Started

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Docs Index](../README.md)

Use this page for the first working session in a fresh checkout. The path is intentionally narrow:
install the canonical host environment, prove that the command plane works, then do tracked work
from a linked `task/*` worktree.

## First Session Path

| Step | Goal                                                            | Command surface                                                        |
| ---- | --------------------------------------------------------------- | ---------------------------------------------------------------------- |
| 1    | Clone the repository and stay on `dev` in the primary checkout. | `git`                                                                  |
| 2    | Converge the tracked host environment.                          | `di-effect env ...`                                                    |
| 3    | Enable local guardrails.                                        | `di-effect repo workspace ...`                                         |
| 4    | Create a linked task worktree before editing tracked files.     | `di-effect repo task-worktree ...`                                     |
| 5    | Prove, commit, and either close locally or export `submit/*`.   | `di-effect policy`, `di-effect test`, `di-effect repo task-branch ...` |

The public command plane is `di-effect ...`. Do not add or document alternate root scripts, direct
package module invocations, or compatibility wrapper commands for normal repository work.

## Prerequisites

- Git for clone, branch, commit, and push operations.
- `pixi` on `PATH`; it is the tracked host environment authority.
- A bootstrap-safe system Python so the checkout-local launcher can start.
- Node.js matching [`.node-version`](../../.node-version) when running schema, Mermaid, or docs
  checks.

Install `pixi` if it is missing:

```bash
curl -fsSL https://pixi.sh/install.sh | bash
```

## Clone

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

Keep this primary checkout on `dev`. It is the coordination and integration root, not the place for
tracked implementation edits.

## Converge The Host Environment

```bash
di-effect env apply
di-effect env doctor
di-effect env python --ensure
```

`di-effect env apply` materializes the tracked Pixi environment from [pixi.toml](../../pixi.toml)
and [pixi.lock](../../pixi.lock), refreshes the locked development requirements proof, and exposes
the public `di-effect` command in the environment. Use `di-effect env python --ensure` when a shell
or IDE needs the exact interpreter path.

Repo root is not a `uv` project surface. Do not run `uv run`, `uv sync`, `uv lock`, `uv add`,
`uv remove`, or `uv venv` at repo root; those commands create non-canonical `.venv/` and `uv.lock`
residue. Root-level `uvx`, `uv tool`, and `uv pip ...` tool flows are acceptable when a runbook
calls for them.

## Enable Local Guardrails

```bash
di-effect repo workspace setup-git
```

This installs tracked hooks from [`.githooks/`](../../.githooks/), local prune defaults, and git
maintenance. The hooks protect branch roles and run the repository proof lanes through the canonical
command plane.

## Create A Task Worktree

Create or reuse a linked task worktree before editing tracked files:

```bash
di-effect repo task-worktree create <task-id>
cd <path-printed-by-create>
```

The branch will be `task/<task-id>`. It is local execution state and must not be pushed. If the
primary checkout already contains dirty tracked changes, preserve them into a task worktree first:

```bash
di-effect repo task-worktree handoff-primary
```

Use `--drop-source --repair-primary` only when you explicitly want the primary checkout cleaned
after the handoff succeeds.

## Daily Edit Loop

Inside the task worktree:

```bash
di-effect control-plane sync-state
# edit tracked files in the task scope
di-effect policy run --mode fast --working-tree-scope
di-effect test run --fast
git add -A
git commit -m "docs(scope): task-id | short summary"
```

For doc-only slices, use the focused documentation gates listed in
[Contributing](contributing.md#documentation-changes) before or instead of broader policy runs when
the affected surface is small.

## Finish The Slice

Local-only finish:

```bash
di-effect repo task-branch closeout task/<task-id> [--delete]
```

Remote review finish:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

Open the merge request as `submit/<task-id> -> dev`. Developers publish only `submit/*`; `task/*`
and `integration/*` stay local-only. Release promotion remains `dev -> master` and is handled by the
maintainer path.

## When Something Drifts

| Symptom                                                 | Repair path                                                                                   |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Tooling command is missing from the active interpreter. | `di-effect repo check runtime dev-toolchain --repair`                                         |
| Environment proof is stale.                             | `di-effect env apply`, then `di-effect env doctor`                                            |
| Task state or peer coordination looks stale.            | `di-effect control-plane sync-state`, then follow its `followups`                             |
| Hosted CI templates or local CI behavior is unclear.    | [CI Contract](../operations/ci-contract.md) and [CI Checklist](../operations/ci-checklist.md) |
| You need exact command forms.                           | [Runbook Registry](../guides/reference/runbook-registry.md)                                   |

## Next Reading

1. [How to Read SSOT Documentation](how-to-read.md)
1. [SSOT Documentation Structure](doc-structure.md)
1. [Rules Overview](rules-overview.md)
1. [Guidelines Overview](guidelines-overview.md)
1. [Contributing](contributing.md)
