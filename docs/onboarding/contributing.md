# Contributing

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Docs Index](../README.md)

Contributions should preserve one repository shape: primary checkout on `dev`, tracked work in a
linked `task/*` worktree, proof through the canonical `di-effect` command plane, and optional remote
review through `submit/*`.

## Branch Roles

| Branch role     | Scope              | Remote publication    | Purpose                                |
| --------------- | ------------------ | --------------------- | -------------------------------------- |
| `task/*`        | local only         | never                 | per-task execution branch              |
| `integration/*` | local only         | never                 | local proof and replay branch          |
| `submit/*`      | remote review      | yes                   | developer-publishable review candidate |
| `dev`           | shared integration | maintainer merge only | canonical active development branch    |
| `master`        | stable release     | maintainer merge only | release branch promoted from `dev`     |

Do not push `task/*` or `integration/*`. For remote review, export a proven task branch:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

Open the merge request as `submit/<task-id> -> dev`. Release promotion remains `dev -> master`.

## GitLab Admin Baseline

<!-- gitlab-branch-governance:begin -->

- Canonical contract: `.config/tooling/repo/gitlab_branch_governance.toml`.
- Validate locally: `di-effect repo branch gitlab-governance`.
- Export locally: `di-effect repo branch gitlab-admin --format markdown|json [--output <path>]`.
- Protect local-only execution branches `task/*` with no developer push and no merge. Those branches
  are local execution state and stay off the canonical remote.
- Protect local-only proof branches `integration/*` with no developer push and no merge. Those
  branches are local proof state and stay off the canonical remote.
- Keep `submit/*` as the only developer-publishable review branch surface. Developers may push it,
  but merging `submit/*` into `dev` still requires `maintainer` authority and approval.
- Protect integration branches `dev`, `develop` with no direct push. The canonical shared branch is
  `dev`; allow merges only from `submit/*`, set merge authority to `maintainer`, and require
  approval.
- Protect release branches `master` with no direct push. Allow merges only from `dev`, `develop`,
  set merge authority to `maintainer`, and require approval.
- Enable merge checks that are edition-agnostic: pipeline must pass, discussions must be resolved,
  squash-on-merge is `required_or_strongly_preferred`, and source-branch deletion is `preferred`.

<!-- gitlab-branch-governance:end -->

## Standard Flow

```bash
di-effect repo task-worktree create <task-id>
cd <path-printed-by-create>
# edit files in the task scope
di-effect policy run --mode fast --working-tree-scope
di-effect test run --fast
git add -A
git commit -m "docs(scope): task-id | short summary"
```

Finish locally:

```bash
di-effect repo task-branch closeout task/<task-id> [--delete]
```

Publish for review:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

If the primary checkout has dirty work, preserve it before editing more tracked files:

```bash
di-effect repo task-worktree handoff-primary
```

Add `--drop-source --repair-primary` only after the handoff succeeds and you want the primary
checkout cleaned.

## Before Editing

1. Resolve the subject owner: docs, package, rule, OpenSpec spec, ADR, DEC, or machine policy.
1. Read the nearest owner README plus any linked SSOT, ADR, DEC, or OpenSpec material.
1. Check path-specific skill activation when operating as an agent:

   ```bash
   di-effect control-plane check skill-activation <path>
   ```

1. For governed work, keep the active control-plane sync-state current:

   ```bash
   di-effect control-plane sync-state
   ```

1. Create or reuse a linked task worktree before tracked edits.

## Documentation Changes

Docs under `docs/` are governed SSOT unless they live under `docs/studies/`.

For existing registered docs, keep the edit in the owner file and run focused checks:

```bash
di-effect docs check governance naming docs/onboarding
di-effect docs check governance registry-validation docs/onboarding
di-effect docs check content doc-anchors docs/onboarding
di-effect docs check fast docs/onboarding
```

When adding, moving, or removing documents:

1. Update [registry.toml](../_meta/registry.toml) and any affected taxonomy, ownership, collection,
   redirect, Sphinx, or portal surfaces.
1. Regenerate/check generated DocOS artifacts:

   ```bash
   di-effect docs artifacts control
   di-effect docs artifacts control --check
   ```

1. Update generated registry views only through the owning command.

Metadata rules:

- Put exactly one parser-stable metadata block immediately after H1.
- Use top-level single-line bullets: `- **Key**: value`.
- Include `Status`, `Last Updated` or `Date`, and `Reference map`.
- Do not use YAML front matter as the active metadata block for governed SSOT Markdown.
- Keep Markdown native; avoid MyST/Sphinx directives in `.md`.

## Code Changes

- Prefer existing package and private-namespace boundaries.
- Do not add package-root re-export shells, alias shims, or compatibility wrappers.
- Keep Python 3.6 compatibility inside `packages/di-effect-compat` and its registered policy only.
- Use public semantic modules for cross-package contracts.
- Keep package-root `__init__.py` files declaration-only unless approved package-level state is
  required.
- Add or adjust tests at the narrowest surface that proves the behavior.

## Required Checks

Choose checks by blast radius:

| Change                                                | Minimum proof                                                          |
| ----------------------------------------------------- | ---------------------------------------------------------------------- |
| Existing docs only                                    | focused docs checks plus `di-effect docs check fast <path>`            |
| Docs metadata, registry, or generated DocOS artifacts | docs governance checks plus `di-effect docs artifacts control --check` |
| Package code                                          | focused tests, changed-scope policy, and relevant type/lint gates      |
| Cross-boundary behavior                               | OpenSpec validation, policy, tests, and docs/runbook updates           |
| CI or hosted templates                                | `di-effect ci templates sync --check` and relevant CI pipeline mode    |

Use the [Runbook Registry](../guides/reference/runbook-registry.md) for exact command forms.

## Hooks And Local Guardrails

Bootstrap hooks once per checkout:

```bash
di-effect repo workspace setup-git
```

Run all configured hooks manually when needed:

```bash
di-effect repo pre-commit run --all-files --hook-stage manual --color
```

The pre-push path blocks publishing `task/*`, `integration/*`, and direct updates to `dev` or
`master`. Branch-publication break-glass keeps proof active:

```bash
DI_EFFECT_HOOKS='push=strict/branch' git push
```

Use `DI_EFFECT_HOOKS='push=skip' git push` only when the entire push lane must be bypassed and the
reason is recorded in task evidence.

## Commit Messages

Use Conventional Commit headers:

```text
type(scope): task-id | short summary
```

Allowed types include `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`,
`chore`, `revert`.

Keep the subject concise and action-oriented. For pure human contributions, `task-id |` is optional;
for control-plane tasks, include it.

## Review Expectations

Before requesting review:

- the task branch is committed;
- focused checks pass or failures are documented with exact blockers;
- generated artifacts are either updated or proven unchanged;
- branch role is correct;
- evidence references are available in the task, handoff, or `var/evidence/<tag>/`.

Remote review should arrive as `submit/<task-id> -> dev`. Local cleanup should use
`di-effect repo task-branch closeout task/<task-id> [--delete]` after the result is landed or no
remote review is needed.
