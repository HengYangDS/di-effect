# Contributing

- **Last Updated**: 2026-04-11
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
contract: remote collaboration exports `submit/*`; it never publishes `task/*` or `integration/*`
in place.
For reviewed collaboration, export a candidate with
`python -m scripts.git.export_submit_branch task/<task-id> --push`, open the merge request
`submit/<task-id> -> dev`, and let approved maintainers merge `dev -> master`.
For pure local closure with no remote review surface, finish with
`python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.
Hosted CI rejects merge or pull requests that target `dev` from any source branch other than
`submit/*`, and rejects merge or pull requests that target `master` from any source branch other
than `dev` (or another tracked integration alias).
Close dev -> master MRs once master is fast-forwarded to avoid stale open requests.
Keep the primary IDE checkout on `dev`, but do tracked implementation work from linked `task/*`
worktrees. New task worktrees auto-resolve their default base from the authoritative local git refs
for `dev`/`origin/dev`; if those refs truly diverge, reconcile them in a clean integration checkout
before creating more task worktrees.
Task branches are local execution branches and must not track `dev` or `origin/dev`; bootstrap now
clears accidental integration upstream bindings so task status stays isolated from integration
ahead/behind noise.
If the primary checkout already has dirty changes, preserve them into a linked task worktree with
`python -m scripts.git.handoff_primary_worktree`; add `--drop-source --repair-primary` only after
you want the primary checkout cleaned and returned to `dev`.
If PyCharm writes hidden shelf state under `.idea/shelf`, recover it with
`python -m scripts.git.recover_ide_shelf`; add `--drop-source --repair-primary` only after the
recovery archive succeeds and you want the source checkout cleaned.
When local task backlog accumulates, audit it with
`python -m scripts.git.audit_task_closeout [--strict]`.
For ordinary local-first finish paths, use
`python -m scripts.git.closeout_task_branch task/<task-id> [--delete] [--promote-master]`.
That wrapper integrates pending task work when needed, retires clean landed task worktrees, and
archives landed ref-only task branches without adding remote writes.
Keep `integrate_task_branch`, `retire_task_worktree`, and `archive_task_branch_refs` for partial
or expert-only flows when you intentionally want those lower-level steps separately.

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
   `python -m scripts.git.audit_task_closeout [--strict]` first to classify the backlog.
1. Run `python -m scripts.git.closeout_task_branch task/<task-id> [--delete]` to replay pending
   task work into `integration/dev`, fast-forward local `dev`, and retire or archive that task
   branch explicitly.
1. If you also close the release lane locally, add `--promote-master` to the closeout command or
   run the guarded release promotion command after `dev` is updated.

Remote/reviewed closure:

1. Create or reuse `task/<task-id>`.
1. Implement and commit only inside that task worktree.
1. Run `python -m scripts.git.export_submit_branch task/<task-id> --push` to replay through local
   proof and publish `submit/<task-id>`.
1. Open the merge request `submit/<task-id> -> dev`.
1. Let maintainers approve and merge into `dev`.
1. Let maintainers approve and merge `dev -> master` when release promotion is required.
1. Sync local `dev`, then run
   `python -m scripts.git.closeout_task_branch task/<task-id> [--delete]`.
   The closeout wrapper will skip replay when the task is already landed and will only retire or
   archive the local task state that remains.

### GitLab Admin Baseline

<!-- gitlab-branch-governance:begin -->

- Canonical contract: `.config/tooling/repo/gitlab_branch_governance.toml`.
- Validate locally: `python -m scripts.checks.check_gitlab_branch_governance_contract`.
- Export locally: `python -m scripts.generate.export_gitlab_branch_governance_admin --format markdown|json [--output <path>]`.
- Protect local-only execution branches `task/*` with no developer push and no merge. Those
  branches are local execution state and stay off the canonical remote.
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

The canonical contributor path is:

1. `ENV-00`: bootstrap the local workspace from the tracked repo contract.
1. `ENV-00D`: resolve the canonical host-env Python path for repo-dependent commands when the shell
   is not already activated inside `di-effect`.
1. `python -m scripts.git.create_task_worktree <task-id>`: implement tracked changes inside linked
   `task/*` worktrees, not in the primary `dev` checkout.
   Add `--ide-apply --open-pycharm` only when that worktree is a PyCharm interaction plane.

Contributor baseline contract:

- One long-lived host dev env only: `di-effect`
- One contributor Python baseline only: `3.12`
- One dependency install truth only: lockfiles under
  [`.config/requirements/`](../../.config/requirements/README.md)
- No per-worktree contributor baseline via `.venv`, `venv`, `var/venvs/dev`, or
  `var/venvs/poetry-dev`
- Docker stays the runtime/deploy boundary, not the default host dev environment
- Runtime/package compatibility for `Python 3.6+` is validated by matrix checks and Docker/runtime
  lanes, not by multiplying host dev baselines

Recommended command sequence on a new machine:

```bash
python -m scripts.ops.bootstrap_local_workspace apply
# PyCharm worktrees only:
# python -m scripts.ops.bootstrap_local_workspace apply --ide pycharm
HOST_PYTHON="$(python -m scripts.env.manage_host_env python --ensure)"
"$HOST_PYTHON" -m scripts.git.setup
```

Optional dependency groups remain additive inside the canonical host env:

- [requirements-optional-pydantic1.txt](../../.config/requirements/requirements-optional-pydantic1.txt)
- [requirements-optional-pydantic2.txt](../../.config/requirements/requirements-optional-pydantic2.txt)
- [requirements-optional-pydantic2-orchestration.txt](../../.config/requirements/requirements-optional-pydantic2-orchestration.txt)
- [requirements-optional-pydantic2-governance.txt](../../.config/requirements/requirements-optional-pydantic2-governance.txt)
- [requirements-optional-pydantic2-db.txt](../../.config/requirements/requirements-optional-pydantic2-db.txt)
- [requirements-optional-pydantic2-dataeng.txt](../../.config/requirements/requirements-optional-pydantic2-dataeng.txt)

Use the pydantic2 base file plus at most one profile per environment.

Compatibility-only paths:

- `ENV-00E` defaults to the canonical host-env summary; use `python -m scripts.env.bootstrap_env --tool legacy` only when a constrained host or package-local experiment intentionally needs a compatibility recipe.
- `ENV-01`, `ENV-02`, `ENV-03`, `ENV-04`, and `ENV-14` are low-level compatibility steps, not the
  normal contributor onboarding path.
- `ENV-08` / `ENV-09` remain package-local Poetry escape hatches, not the repo-wide default.

---

## IDE Alignment

- `ENV-00` is IDE-neutral by default.
- Use `python -m scripts.ops.bootstrap_local_workspace apply --ide pycharm` when the current
  checkout is a PyCharm worktree or when you want to seed `.idea` from scratch.
- Once a worktree already has local `.idea`, ordinary `ENV-00` doctor/apply runs keep that PyCharm
  state aligned automatically.
- See [IDE Tooling](../guides/reference/ide-tooling.md) for PyCharm + Ruff + Mypy alignment.
- Ruff is the only formatter; reformat must match `python -m ruff format`.
- MyPy must read [`pyproject.toml`](../../pyproject.toml) and use the same interpreter as the CLI.
- For targeted repair, sync the tracked PyCharm template with `just ide-sync`, then apply locally with
  `python -m scripts.run.run_ide_apply`
  ([run_ide_apply.py](../../scripts/run/run_ide_apply.py)) (or `just ide-apply`, or
  `python -m scripts.sync.sync_ide_settings --ide-dir .idea`
  ([sync_ide_settings.py](../../scripts/sync/sync_ide_settings.py))).

---

## Required Checks

Run these before opening a merge request:

See [Runbook Registry](../guides/reference/runbook-registry.md) for exact commands.

Run them from the canonical host env: activate `di-effect` or resolve `ENV-00D` first.

- Full local CI-equivalent gate: `python -m scripts.run.run_ci_pipeline --mode full`
  (optional alias: `just ci`)
- Strict gate for hosted CI parity:
  `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates --hosted-templates-require-present`
  (optional alias: `just ci-strict`)
- Collaboration auto-hardening (safe autofix + drift discovery):
  `python -m scripts.maintenance.harden_collaboration --apply --refresh-cli-metadata`
  (optional alias: `just collab-autofix`)
- Policy gate: RUN-01
- Tests: RUN-10
- Format + lint + type-check: RUN-90/RUN-91/RUN-92

---

## Optional Local Hooks

- Enable repo git hooks: `git config core.hooksPath .githooks` (enforces UTF-8 no BOM + LF on staged
  files).
- Repo `pre-push` hook runs collaboration hardening + fast local CI before push. It blocks
  publishing `task/*`, `integration/*`, and direct `dev`/`master` updates by default, and it
  requires remote `submit/*` publication to originate from local `submit/*` branches so the remote
  path stays `submit/* -> dev -> master`. Break-glass branch publication override:
  `DI_EFFECT_ALLOW_RESTRICTED_BRANCH_PUSH=1 git push`. Full emergency bypass:
  `DI_EFFECT_SKIP_PRE_PUSH=1 git push`.
- Bootstrap git hygiene defaults (hooks + local prune + workspace doctor): `just git-setup`.
- Optional global prune defaults: `just git-setup-global`.
- Automatic branch cleanup runs after merge/rebase on `dev`/`master`/`main` and removes merged
  `origin/agents/*` branches plus merged local legacy `agents/*` branches. It preserves `task/*`
  branches and any branch still bound to an active linked worktree. Use `just git-clean` or
  `just git-clean-dry` to run manually.
- Pre-commit hooks are optional but recommended (ENV-19 + RUN-93; run with RUN-96; config lives at
  [`.pre-commit-config.yaml`](../../.pre-commit-config.yaml)). The set includes:

  - Secrets: gitleaks ([`.gitleaksignore`](../../.gitleaksignore) supports fingerprints for false
    positives).
  - Schemas: check-jsonschema (JSON draft-07) + Spectral (JSON/YAML schemas, manual stage, pinned
    CLI version).
  - Notebooks: nbstripout to drop outputs.
  - Shell/formatting: shfmt, shellcheck, YAML/JSON/TOML formatters, yamllint, taplo.
  - Python: Ruff format/lint, mypy, docformatter, pydoclint, SSOT policy hooks.
    To ignore a gitleaks false positive, capture the finding fingerprint from the hook output and add
    it to [`.gitleaksignore`](../../.gitleaksignore) (one per line; comments with `#` allowed).
    Prefer rotating or deleting the secret instead of ignoring when possible.
  - Approval for gitleaks ignores: open a ticket/ADR with fingerprint, file path, justification,
    and remediation plan; get reviewer sign-off before adding to
    [`.gitleaksignore`](../../.gitleaksignore).

---

## Hosted CI Templates (Optional)

- This repo keeps hosted CI definitions as templates under
  [`.config/ci/README.md`](../../.config/ci/README.md).
- Generate GitHub workflow on demand:
  `python -m scripts.sync.sync_ci_templates --target github --force`.
- Generate GitLab pipeline on demand:
  `python -m scripts.sync.sync_ci_templates --target gitlab --force`.
- Check generated hosted CI files against templates:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check`.
- Enforce generated hosted file presence:
  `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`.
- Operational checklist: [CI Execution Checklist](../operations/ci-checklist.md).

---

## Documentation

- Canonical docs live in [Architecture](../architecture/README.md), [Guides](../guides/README.md),
  [ADR](../adr/README.md), [DEC](../dec/README.md), and [Planning](../planning/README.md). Update
  the registry and counts when those docs change.
- Keep SSOT metadata immediately under the H1 as one contiguous block of top-level single-line
  `- **Key**: value` bullets. Do not place intro paragraphs or indented continuation lines before
  the block ends. Contract: [Document Metadata](../../rules/guidelines/metadata.md).
- Follow the design style guide: [design-style-guide.md](../guides/design/design-style-guide.md)
- Format Markdown with `python -m scripts.run.run_markdown_format`
  ([run_markdown_format.py](../../scripts/run/run_markdown_format.py)).
- Normalize EOF/thematic breaks with `python -m scripts.maintenance.normalize_markdown_eof`
  ([normalize_markdown_eof.py](../../scripts/maintenance/normalize_markdown_eof.py)) and
  `python -m scripts.maintenance.normalize_markdown_thematic_breaks`
  ([normalize_markdown_thematic_breaks.py](../../scripts/maintenance/normalize_markdown_thematic_breaks.py)).
- Use native Markdown in .md (avoid Sphinx/MyST directives); run
  `python -m scripts.run.run_doc_checks_fast` for quick validation.
- Use `python -m scripts.checks.check_ssot_metadata` when you need a focused metadata-only gate for
  the documents you just changed.

---

## Requirements Files

- [requirements-dev.txt](../../.config/requirements/requirements-dev.txt) and generated optional
  pydantic profiles such as
  [requirements-optional-pydantic1.txt](../../.config/requirements/requirements-optional-pydantic1.txt)
  and
  [requirements-optional-pydantic2.txt](../../.config/requirements/requirements-optional-pydantic2.txt)
  are auto-generated.
- SSOT is [`pyproject.toml`](../../pyproject.toml)
  (`tool.di_effect.dev_requirements` + package metadata).
- Update via RUN-61 (dev requirements) and RUN-63 (optional requirement groups).

---

## Commit Messages

- Use Conventional Commit headers: `type(scope): summary`.
- When using control-plane tasks, use: `type(scope): task_id | summary`.
- For pure human contributions, `task_id |` is optional, but `type` is required.
- Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`,
  `revert`.
- Enable hooks locally with the canonical host env interpreter
  (`HOST_PYTHON="$(python -m scripts.env.manage_host_env python --ensure)"` then
  `"$HOST_PYTHON" -m scripts.git.setup`) to enforce `commit-msg`.
- CI validates commit subjects (and MR title when present) on merge requests and branch
  pipelines to prevent bypass.
- Local `python -m scripts.checks.check_commit_messages` defaults to
  `@{upstream}..HEAD` (or `HEAD` without an upstream); use `--range` to override.
- Prefer squash merges in GitLab/GitHub to keep history linear and avoid merge commit noise.

---

## Tips

- Prefer `di_effect_compat.*` modules for cross-version shims.
- Keep Python 3.6 compatibility in mind when adding syntax or dependencies.
- Keep commit messages concise and action-oriented.
