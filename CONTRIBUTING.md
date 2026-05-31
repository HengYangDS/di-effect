# Contributing

- **Status**: Active
- **Last Updated**: 2026-05-27
- **Reference map**: [Docs Index](docs/README.md)

This root file is the canonical GitLab contribution guide for the project. It preserves one
repository shape: primary checkout on `dev`, tracked work in a linked `task/*` worktree, proof
through the canonical `di-effect` command plane, and optional remote review through `submit/*`.

## Branch Roles

- `task/*`: local execution branch for one task. Never publish it.
- `integration/*`: local proof and replay branch. Never publish it.
- `submit/*`: developer-publishable remote review branch.
- `dev`: shared integration branch; maintainer merge only.
- `master`: stable release branch promoted from `dev`; maintainer merge only.

For remote review, export a proven task branch:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

Open the merge request as `submit/<task-id> -> dev`. Release promotion remains `dev -> master`.

---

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
  `dev`; maintainer closeout push is `yes`; allow merges only from `submit/*`, set merge authority
  to `maintainer`, and require approval.
- Protect release branches `master` with no direct push. Maintainer closeout push is `yes`. Allow
  merges only from `dev`, `develop`, set merge authority to `maintainer`, and require approval.
- Enable merge checks that are edition-agnostic: pipeline must pass, discussions must be resolved,
  squash-on-merge is `required_or_strongly_preferred`, and source-branch deletion is `preferred`.
- Classify GitLab project-surface observations in this order: `project_metadata`,
  `branch_protection`, `commit_signature`, `license_detection`. Require default branch `master`,
  license key `apache-2.0`, and commit signature status `verified` when retained API payloads are
  supplied.

<!-- gitlab-branch-governance:end -->

---

## Before Editing

1. Resolve the subject owner: docs, package, rule, OpenSpec spec, ADR, DEC, or machine policy.
1. Read the nearest owner README plus linked SSOT, ADR, DEC, or OpenSpec material.
1. Check path-specific skill activation when operating as an agent:

   ```bash
   di-effect control-plane check skill-activation <path>
   ```

1. For governed work, keep control-plane sync-state current:

   ```bash
   di-effect control-plane sync-state
   ```

1. Create or reuse a linked task worktree before tracked edits.

---

## Worktree Loop

If the primary checkout has dirty work, preserve it before editing more tracked files:

```bash
di-effect repo task-worktree handoff-primary
```

Add `--drop-source --repair-primary` only after the handoff succeeds and you want the primary
checkout cleaned.

Start tracked work in a linked task worktree:

```bash
di-effect repo task-worktree create <task-id>
cd <path-printed-by-create>
```

Then edit and prove the changed scope:

```bash
# edit files in the task scope
di-effect policy run --mode fast --working-tree-scope
```

Add focused docs checks or tests from [Required Checks](#required-checks), then commit:

```bash
git add -A
git commit -m "docs(scope): task-id | short summary"
```

Finish commands run from the primary checkout on `dev`.

For local-only closure:

```bash
di-effect repo task-branch closeout task/<task-id> [--delete]
```

For remote review:

```bash
di-effect repo task-branch export-submit task/<task-id> --push
```

---

## Documentation Changes

Docs under `docs/` are governed SSOT unless they live under `docs/studies/`.

For existing registered docs, keep the edit in the owner file and run focused checks:

```bash
di-effect docs normalize markdown thematic-breaks --check docs/onboarding
di-effect docs check governance naming docs/onboarding
di-effect docs check governance registry-validation docs/onboarding
di-effect docs check quality ssot-metadata docs/onboarding
di-effect docs check content doc-anchors docs/onboarding
di-effect docs check fast docs/onboarding
```

When adding, moving, or removing documents:

1. Update [registry.toml](docs/_meta/registry.toml).
1. Update affected taxonomy, ownership, collection, redirect, Sphinx, or portal surfaces.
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
- Do not use `---` as metadata punctuation; let the thematic-break normalizer place section breaks.
- Keep Markdown native; avoid MyST/Sphinx directives in `.md`.

---

## Code Changes

- Prefer existing package and private-namespace boundaries.
- Do not add package-root re-export shells, alias shims, or compatibility wrappers.
- Use Python 3.12 stdlib APIs directly; do not reintroduce the retired `di_effect_foundation`
  namespace.
- Use public semantic modules for cross-package contracts.
- Keep package-root `__init__.py` files declaration-only unless approved package-level state is
  required.
- Add or adjust tests at the narrowest surface that proves the behavior.

---

## Required Checks

- Existing docs only: focused docs checks plus `di-effect docs check fast <path>`.
- Docs metadata, registry, or generated DocOS artifacts: `di-effect docs artifacts control --check`
  plus focused governance checks.
- Package code: focused tests, changed-scope policy, and relevant type/lint gates.
- Cross-boundary behavior: OpenSpec validation, policy, tests, and docs/runbook updates.
- CI or hosted templates: `di-effect ci templates sync --check` and the relevant CI pipeline mode.

Use the [Runbook Registry](docs/guides/reference/runbook-registry.md) for exact command forms.

---

## Hooks and Local Guardrails

Bootstrap hooks once per checkout:

```bash
di-effect repo workspace setup-git
```

Run all configured hooks manually before pushing a change set or after editing hook-owned surfaces:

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

---

## Commit Messages

Use Conventional Commit headers:

```text
type(scope): task-id | short summary
```

Allowed types include `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`,
`chore`, `revert`.

Keep the subject concise and action-oriented. For pure human contributions, `task-id |` is optional;
for control-plane tasks, include it.

---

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
