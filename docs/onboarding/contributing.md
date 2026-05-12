---
Status: stable
Date: 2026-04-14
---

# Contributing

- **Last Updated**: 2026-04-21
- **Reference map**: [Docs Index](../README.md)

Thanks for contributing to di-effect!

## Branching

- master: release and stable integration
- dev: active development work

Use one branch lifecycle model in both offline and remote collaboration:

- Local/offline closure: `task/* -> integration/dev -> dev -> master`
- Remote/reviewed closure: `task/* -> integration/dev -> submit/* -> dev -> master`

`task/*` is the local execution branch. `integration/dev` is the local-only proof lane. `submit/*`
is the only remote review-candidate branch role for developers. Branch role is part of the repo
contract: remote collaboration exports `submit/*`; it never publishes `task/*` or `integration/*` in
place. For reviewed collaboration, export a candidate with
`di-effect repo task-branch export-submit task/<task-id> --push`, open the merge request
`submit/<task-id> -> dev`, and let approved maintainers merge `dev -> master`. For pure local
closure with no remote review surface, finish with
`di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`. Hosted CI
rejects merge or pull requests that target `dev` from any source branch other than `submit/*`, and
rejects merge or pull requests that target `master` from any source branch other than `dev` (or
another tracked integration alias). Close dev -> master MRs once master is fast-forwarded to avoid
stale open requests. Keep the primary IDE checkout on `dev`, but do tracked implementation work from
linked `task/*` worktrees. New task worktrees auto-resolve their default base from the authoritative
local git refs for `dev`/`origin/dev`; if those refs truly diverge, reconcile them in a clean
integration checkout before creating more task worktrees. Task branches are local execution branches
and must not track `dev` or `origin/dev`; bootstrap now clears accidental integration upstream
bindings so task status stays isolated from integration ahead/behind noise. If the primary checkout
already has dirty changes, preserve them into a linked task worktree with
`di-effect repo task-worktree handoff-primary`; add `--drop-source --repair-primary` only after you
want the primary checkout cleaned and returned to `dev`. If PyCharm writes hidden shelf state under
`.idea/shelf`, recover it with `di-effect repo workspace recover-ide-shelf`; add
`--drop-source --repair-primary` only after the recovery archive succeeds and you want the source
checkout cleaned. When local task backlog accumulates, audit it with
`di-effect repo task-branch audit-closeout [--strict]`. For ordinary local-first finish paths, use
`di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`. That closeout
flow integrates pending task work when the relevant scope requires it, preserves landed dirty local
state into a replacement task worktree when the relevant scope requires it, retires clean landed
task worktrees, and archives landed ref-only task branches without adding remote writes. Keep
`di-effect repo task-branch integrate`, `di-effect repo task-worktree retire`, and
`di-effect repo task-branch archive-refs` for partial or expert-only flows when you intentionally
want those lower-level steps separately.

### Branch Role Matrix

This model keeps local-only and hosted-review flows logically identical. The only extra step in the
hosted path is exporting the proven result as `submit/*` for maintainer review.

| Branch role     | Scope                   | Developer push | Maintainer merge                        | Purpose                                                                   |
| --------------- | ----------------------- | -------------- | --------------------------------------- | ------------------------------------------------------------------------- |
| `task/*`        | local only              | local only     | n/a                                     | per-task execution branch; never publish                                  |
| `integration/*` | local only              | local only     | n/a                                     | proof lane used to replay and verify finished task work                   |
| `submit/*`      | remote review surface   | yes            | yes, into `dev` if approval is required | per-task review candidate branch                                          |
| `dev`           | shared canonical branch | no direct push | yes, from `submit/*` only               | team integration branch; there is one shared `dev`, not one per developer |
| `master`        | shared canonical branch | no direct push | yes, from `dev` only                    | stable release branch                                                     |

Multiple developers do not publish personal `dev` branches. Each developer keeps the primary
checkout on the shared local `dev`, implements work inside linked `task/*` worktrees, proves the
result via `integration/*`, and publishes only `submit/<task-id>` when remote review is needed.

### Standard Operator Flows

Use the same local execution model in both cases. The only difference is whether you publish the
proven result as `submit/*` for remote review.

Local/offline closure:

1. Create or reuse `task/<task-id>`.
1. Implement and commit only inside that task worktree.
1. If multiple local task branches need cleanup, run
   `di-effect repo task-branch audit-closeout [--strict]` first to classify the backlog.
1. Run `di-effect repo task-branch closeout task/<task-id> [--delete]` to replay pending task work
   into `integration/dev`, fast-forward local `dev`, and either preserve, retire, or archive that
   task branch explicitly according to its local state.
1. If you also close the release lane locally, add `--promote-master` to the closeout command or run
   the guarded release promotion command after `dev` is updated.

Remote/reviewed closure:

1. Create or reuse `task/<task-id>`.
1. Implement and commit only inside that task worktree.
1. Run `di-effect repo task-branch export-submit task/<task-id> --push` to replay through local
   proof and publish `submit/<task-id>`.
1. Open the merge request `submit/<task-id> -> dev`.
1. Let maintainers approve and merge into `dev`.
1. Let maintainers approve and merge `dev -> master` when release promotion is required.
1. Sync local `dev`, then run `di-effect repo task-branch closeout task/<task-id> [--delete]`. The
   closeout flow will skip replay when the task is already landed and will only retire or archive
   the local task state that remains.

### GitLab Admin Baseline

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

---

## Development Setup

For direct copy/paste setup commands, start with [Getting Started](getting-started.md).

Canonical local development uses the tracked host env only.

- Preflight the host env contract: ENV-00.
- Create or reconcile the canonical host env: ENV-01.
- Resolve the canonical interpreter path when shell activation is uncertain: ENV-02.
- Refresh pinned dev dependencies in the active host env: ENV-03.
- Use ENV-04 only when a floating `.txt` reinstall is intentionally required.
- Validate or repair the active host interpreter toolchain: ENV-19.
- Install optional pydantic profiles only in purpose-built non-shared envs: ENV-17 or ENV-18.
- Lockfile refresh: RUN-72 (all lockfiles) or RUN-73 (optional only).
- Host-env authority is `pixi`; `mise` and `.envrc` are optional projections only, never the repo
  authority plane.

---

## IDE Alignment

- See [IDE Tooling](../guides/reference/ide-tooling.md) for PyCharm + Ruff + Mypy alignment.
- Ruff is the only formatter; reformat must match `ruff format`.
- MyPy must read [`pyproject.toml`](../../pyproject.toml) and use the same interpreter as the CLI.
- Sync the tracked PyCharm template with
  `di-effect workspace ide sync --ide-dir .config/ide/pycharm`, then apply locally with
  `di-effect workspace ide apply` ([`apply.py`][ref-1]). Use
  `di-effect workspace ide sync --ide-dir .idea` ([`settings.py`][ref-2]) only for low-level direct
  sync.

---

## Required Checks

Run these before opening a merge request:

See [Runbook Registry](../guides/reference/runbook-registry.md) for exact commands.

- Full local CI-equivalent gate: `di-effect ci pipeline --mode full`
- Strict gate for hosted CI parity:
  `di-effect ci pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
- Collaboration contract refresh: `di-effect repo governance report handoff-recovery`
- Policy gate: RUN-01
- Tests: RUN-10
- Format + lint + type-check: RUN-90/RUN-91/RUN-92

---

## Optional Local Hooks

- Bootstrap tracked git hook + local prune defaults: `di-effect repo workspace setup-git`. This
  wires [`.githooks/`](../../.githooks/), enables local prune defaults, and registers git
  maintenance.
- Repo `pre-push` hook runs collaboration hardening + fast local CI before push. It blocks
  publishing `task/*`, `integration/*`, and direct `dev`/`master` updates by default, and it
  requires remote `submit/*` publication to originate from local `submit/*` branches so the remote
  path stays `submit/* -> dev -> master`. Branch-publication break-glass keeps the active proof lane
  and moves into `push=` itself: `DI_EFFECT_HOOKS='push=strict/branch' git push`. Full emergency
  bypass is `DI_EFFECT_HOOKS='push=skip' git push`.
- Optional global prune defaults: `di-effect repo workspace setup-git --global-prune`.
- Automatic branch cleanup runs after merge/rebase on `dev`/`master`/`main`, refreshes remote refs,
  and deletes merged local branch residue. It preserves protected integration/release branches,
  local-only `task/*` and `integration/*` branches, and any branch still bound to an active linked
  worktree. Run `di-effect repo workspace clean-branches` manually, or
  `di-effect repo workspace clean-branches --dry-run` to preview candidates.
- Pre-commit hooks are optional but recommended (run ENV-19 first, then RUN-93 / RUN-96; config
  lives at [`.pre-commit-config.yaml`](../../.pre-commit-config.yaml)). The set includes:

  - Secrets: gitleaks, invoked by hosted CI from the full pre-commit config at the manual stage
    ([`.gitleaksignore`](../../.gitleaksignore) supports fingerprints for false positives).
  - Schemas: check-jsonschema (JSON draft-07) + Spectral (JSON/YAML schemas, manual stage, pinned
    CLI version).
  - Notebooks: nbstripout to drop outputs.
  - Shell/formatting: shfmt, shellcheck, YAML/JSON/TOML formatters, yamllint, taplo.
  - Python: Ruff format/lint, mypy, docformatter, pydoclint, SSOT policy hooks. To ignore a gitleaks
    false positive, capture the finding fingerprint from the hook output and add it to
    [`.gitleaksignore`](../../.gitleaksignore) (one per line; comments with `#` allowed). Prefer
    rotating or deleting the secret instead of ignoring when possible.
  - Approval for gitleaks ignores: open a ticket/ADR with fingerprint, file path, justification, and
    remediation plan; get reviewer sign-off before adding to
    [`.gitleaksignore`](../../.gitleaksignore).

---

## Hosted CI Templates (Optional)

- This repo keeps hosted CI definitions as templates under
  [`.config/ci/README.md`](../../.config/ci/README.md).
- Generate GitHub workflow on demand: `di-effect ci templates sync --target github --force`.
- Generate GitLab pipeline on demand: `di-effect ci templates sync --target gitlab --force`.
- Check generated hosted CI files against templates:
  `di-effect ci templates sync --target github,gitlab --check`.
- Enforce generated hosted file presence:
  `di-effect ci templates sync --target github,gitlab --check --require-present`.
- Operational checklist: [CI Execution Checklist](../operations/ci-checklist.md).

---

## Documentation

- Canonical docs live in [Architecture](../architecture/README.md), [Guides](../guides/README.md),
  [ADR](../adr/README.md), [DEC](../dec/README.md), and [Planning](../planning/README.md). Update
  the registry and counts to satisfy the stated contract.
- Keep SSOT metadata immediately under the H1 as one contiguous block of top-level single-line
  `- **Key**: value` bullets. Do not place intro paragraphs or indented continuation lines before
  the block ends. Contract: [Document Metadata](../../rules/guidelines/metadata.md).
- Follow the design style guide: [design-style-guide.md](../guides/design/design-style-guide.md)
- Format Markdown with `di-effect docs format markdown` ([**main**.py][ref-3]).
- Normalize EOF/thematic breaks with `di-effect docs normalize markdown eof` ([eof.py][ref-4]) and
  `di-effect docs normalize markdown thematic-breaks` ([thematic_breaks.py][ref-5]).
- Use native Markdown in .md (avoid Sphinx/MyST directives); run `di-effect docs check fast` for
  quick validation.
- Use `di-effect docs check quality ssot-metadata` when you need a focused metadata-only gate for
  the documents you just changed.

---

## Requirements Files

- [requirements-dev.txt](../../.config/requirements/requirements-dev.txt) and generated optional
  pydantic profiles such as [requirements-optional-pydantic1.txt][ref-6] and
  [requirements-optional-pydantic2.txt][ref-7] are auto-generated.
- SSOT is [`pyproject.toml`](../../pyproject.toml) (`tool.di_effect.dev_requirements` + package
  metadata).
- Update via RUN-61 (dev requirements) and RUN-63 (optional requirement groups).

---

## Commit Messages

- Use Conventional Commit headers: `type(scope): summary`.
- When using control-plane tasks, use: `type(scope): task_id | summary`.
- For pure human contributions, `task_id |` is optional, but `type` is required.
- Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`,
  `revert`.
- Enable hooks locally with the tracked workspace setup workflow in
  `di-effect repo workspace setup-git` to enforce `commit-msg`.
- CI validates commit subjects (and MR title when present) on merge requests and branch pipelines to
  prevent bypass.
- Local `di-effect repo branch commit-messages` defaults to `@{upstream}..HEAD` (or `HEAD` without
  an upstream); use `--range` to override.
- Prefer squash merges in GitLab/GitHub to keep history linear and avoid merge commit noise.

---

## Tips

- Prefer `di_effect_compat.*` modules for cross-version shims.
- Keep Python 3.6 compatibility in mind when adding syntax or dependencies.
- Keep commit messages concise and action-oriented.

[ref-1]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-2]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-3]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py
[ref-4]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/eof.py
[ref-5]: ../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/thematic_breaks.py
[ref-6]: ../../.config/requirements/requirements-optional-pydantic1.txt
[ref-7]: ../../.config/requirements/requirements-optional-pydantic2.txt
