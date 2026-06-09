# Getting Started

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Docs Index](../../README.md)

Use this page to turn a fresh checkout into one proven local task path. It is not a tour of the
repository. The target state is concrete: primary checkout on `dev`, canonical host environment,
local guardrails installed, tracked edits in a linked `task/*` worktree, focused proof recorded, and
the task ready for closeout or review export.

## Session Contract

The first session is complete only when these facts are true:

- the primary checkout remains on `dev`;
- the `di-effect ...` command plane resolves from the tracked Pixi host environment;
- local git hooks and branch-role guardrails are installed;
- tracked edits happen only in a linked `task/*` worktree;
- proof is scoped to the changed subject before broad gates run; and
- local finish uses closeout, while remote review uses a generated `submit/*` branch.

The public command plane is `di-effect ...`. Do not document alternate root scripts, direct package
module invocations, or compatibility wrapper commands for normal repository work.

---

## Prerequisites

- Git for clone, branch, commit, and push operations.
- `pixi` on `PATH`; Pixi is the tracked host environment authority.
- A bootstrap-safe system Python so the checkout-local launcher can start.
- Node.js matching [`.node-version`](../../../.node-version) when schema, Mermaid, or docs checks
  run.

Install `pixi` only if it is missing:

```bash
curl -fsSL https://pixi.sh/install.sh | bash
```

---

## Primary Checkout

```bash
git clone <your-gitlab-url>/di-effect.git
cd di-effect
```

The primary checkout is the coordination and integration root. Keep it on `dev`. If it already
contains tracked dirty work, preserve that work before creating more changes:

```bash
di-effect repo task-worktree handoff-primary
```

Add `--drop-source --repair-primary` only after the handoff succeeds and you want the primary
checkout cleaned.

---

## Host Environment

```bash
di-effect env apply
di-effect env doctor
di-effect env python --ensure
```

`di-effect env apply` materializes the tracked Pixi environment from [pixi.toml](../../../pixi.toml)
and [pixi.lock](../../../pixi.lock). `di-effect env doctor` checks that the active shell is using
that environment. `di-effect env python --ensure` prints the interpreter path for IDEs and shells
that need an explicit binding.

Repo root is not a `uv` project surface. Do not run `uv run`, `uv sync`, `uv lock`, `uv add`,
`uv remove`, or `uv venv` at repo root. Root-level `uvx`, `uv tool`, and `uv pip ...` tool flows are
acceptable only when a runbook calls for them.

If a repo-root `uv run pytest ...` command fails, treat the command as invalid evidence, not as a
reason to add root `pyproject.toml`, `uv.lock`, or `.venv` project state. Repair or re-enter the
tracked Pixi host environment, then rerun tests through `di-effect test run`.

---

## Local Guardrails

```bash
di-effect repo workspace setup-git
```

This installs tracked hooks from [`.githooks/`](../../../.githooks), local prune defaults, and git
maintenance. The hooks protect branch roles and route repository proof through the canonical command
plane.

---

## Task Worktree

Create or reuse a linked task worktree before editing tracked files. Run this from the primary
checkout:

```bash
di-effect repo task-worktree create <task-id>
cd <path-printed-by-create>
```

The branch is `task/<task-id>`. It is local execution state and must not be pushed.

For IDE work, the same command can apply the tracked PyCharm template and open the task worktree:

```bash
di-effect repo task-worktree create <task-id> --ide-apply --open-pycharm
```

Add `--mcp-sync-local-clients` only when the task worktree needs project-local MCP client configs.
Add `--mcp-ensure-venv` only when the task needs a runnable repo-local MCP venv immediately; it also
syncs the MCP client configs.

---

## Proof Loop

Run proof from inside the task worktree. Start narrow, then widen only when the subject crosses a
contract boundary:

```bash
di-effect control-plane sync-state
# edit tracked files in the task scope
di-effect policy run --mode fast --working-tree-scope
```

For doc-only changes, use the focused documentation checks in
[Contributing](../../../CONTRIBUTING.md#documentation-changes) before broad policy. For package
behavior, add focused tests and then use the fast test lane when the affected code path warrants it:

```bash
di-effect test run --no-coverage --no-report -- tests/unit/path/to/test_file.py
di-effect test run --fast
di-effect test run
```

Commit only after the focused proof is understood:

```bash
git add -A
git commit -m "docs(scope): task-id | short summary"
```

---

## Finish

Run finish commands from the primary checkout on `dev`.

For local-only closure, replay and close the task branch:

```bash
di-effect repo task-branch closeout task/<task-id> [--delete]
```

For remote review, export the proven task branch to the only developer-publishable branch role:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

Open the merge request as `submit/<task-id> -> dev`. Developers publish only `submit/*`; `task/*`
and `integration/*` stay local-only. Release promotion remains `dev -> master` and follows the
maintainer path.

---

## Recovery Stops

- Missing tool in the active interpreter: repair with
  `di-effect repo check runtime dev-toolchain --repair`.
- Stale environment proof: rerun `di-effect env apply`, then `di-effect env doctor`.
- Stale task or peer coordination state: rerun `di-effect control-plane sync-state` and follow its
  `followups`.
- CI behavior unclear: read [CI Contract](../../operations/ci-contract.md) and
  [CI Checklist](../../operations/ci-checklist.md).
- Exact command form unclear: use [Runbook Registry](../reference/runbook-registry.md).

---

## Next Reading

1. [How to Read SSOT Documentation](how-to-read.md)
1. [SSOT Documentation Structure](doc-structure.md)
1. [Rules Overview](rules-overview.md)
1. [Guidelines Overview](guidelines-overview.md)
1. [Contributing](../../../CONTRIBUTING.md)
