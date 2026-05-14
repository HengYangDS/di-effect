# IDE Tooling

- **Status**: Active
- **Last Updated**: 2026-04-17
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Goals

- Ensure IDE reformat output matches CLI (`di-effect repo check quality ruff format`).
- Ensure IDE lint/type warnings match CLI gates (Ruff + Mypy).
- Keep Python 3.6+ compatibility while defaulting dev to Python 3.12.

---

## Canonical Successors

- [`pyproject.toml`](../../../pyproject.toml) is the single source of truth for lint/format/type
  config.
- [`.editorconfig`](../../../.editorconfig) is the source of truth for indentation and line endings.
- [`.config/ide/pycharm/`](../../../.config/ide/pycharm/) stores the tracked PyCharm template
  (generated from SSOT).
- The template also normalizes core project metadata such as module linkage and VCS root mapping.
- `di-effect workspace ide apply` ([`apply.py`][ref-1]) and
  `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py` ([source][ref-2])
  `--ide-dir .idea` treat the tracked template as the source for dedicated shared PyCharm files such
  as Ruff, Mypy, code style, and inspection profiles, so local drift in those files is overwritten
  on apply.
- Runbooks: [Runbook Registry](runbook-registry.md) ([RUN-90](runbook-registry.md) via
  `packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py` ([source][ref-3]);
  [RUN-91](runbook-registry.md) / [RUN-92](runbook-registry.md) via
  [`pyproject.toml`](../../../pyproject.toml) + Ruff).

---

## Notes

- Set the project interpreter to Python 3.12 (default dev version).
- Ensure the project/module SDK resolves to a real local interpreter.
  `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py` ([source][ref-4])
  only syncs the SDK name reference; it does not provision interpreters on the machine.
- Keep the project interpreter on the canonical pixi host env (or the path printed by
  `di-effect env python --ensure`). Do not create repo-root `uv` project SDKs; they materialize
  `.venv/` and `uv.lock` beside the real root entry surfaces.
- Run `di-effect env apply` after creating or repairing the canonical env so the env-local
  `di-effect` command shim exists for activated shells and IDE terminal PATHs.
- Do not rely on PyCharm language level for Python 3.6 compatibility. Current PyCharm releases
  support Python 3.9+ syntax in the IDE; use
  `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability` `py36.py`
  ([source][ref-5]) ([RUN-06](runbook-registry.md)) as the canonical Python 3.6 syntax gate.
- Optional hardening: the tracked template ships an additional inspection profile named
  `Python 3.6 Compatibility` that enables `PyCompatibilityInspection` for Python 3.6. It is
  intentionally not the default profile because it adds IDE-only warnings beyond CLI parity.
- Enable EditorConfig support so [`.editorconfig`](../../../.editorconfig) is enforced.
- Enable per-project code style and select the Project scheme for Python.
- Keep file encoding as UTF-8 and line separators as LF (EditorConfig will enforce).

---

## Ruff Integration (Reformat + Lint)

Use Ruff as the only formatter to guarantee CLI parity.

- Install/enable the JetBrains Ruff plugin (or use built-in Ruff support in newer IDEs).
- Enable Ruff integration in PyCharm settings.
- Enable **Use Ruff Format** (or equivalent) so Reformat uses Ruff.
- Enable **Run Ruff on Reformat Code**; optional: Run Ruff on Save.
- Enable Ruff import optimization; disable PyCharm "Optimize imports" to avoid drift.
- Ensure Ruff uses project configuration ([`pyproject.toml`](../../../pyproject.toml)).
- Prefer a single global Ruff executable pinned to the repo version for cross-project consistency.
- If using a project environment, keep the Ruff version aligned to SSOT.

This guarantees IDE Reformat == `di-effect repo check quality ruff format`.

Note: Ruff only supports Python 3.7+ syntax; runtime compatibility remains 3.6. Use the Python 3.6
syntax gate `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability`
`py36.py` ([source][ref-6]), [RUN-06](runbook-registry.md)) for enforcement.

---

## Mypy Integration (Type Check)

- Use [`pyproject.toml`](../../../pyproject.toml) for MyPy settings.
- Use the project interpreter, or set `DI_EFFECT_MYPY_PYTHON` to a Python with mypy installed.
- Run type checks from the IDE using the same interpreter as the CLI.
- CLI equivalent: `packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py`
  ([source][ref-7]) (`di-effect repo check quality mypy`, [RUN-90](runbook-registry.md)).

---

## Inspection Parity Profiles

PyCharm has many inspections that can add extra warnings beyond Ruff/Mypy. To avoid mismatches,
create a dedicated inspection profile:

### Repo standard (strict parity required)

- Disable all inspections except Ruff and Mypy.
- This removes IDE-only warnings so the IDE matches CLI gates exactly.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py` ([source][ref-8])
  enforces this for the Project Default profile.

### Optional local-only hardening

- If a developer wants early IDE warnings for Python 3.6 compatibility, switch to the tracked
  `Python 3.6 Compatibility` profile or clone it locally instead of changing the tracked
  `Project Default` profile.
- Keep the tracked profile strict so shared IDE state does not drift from CLI parity.

---

## Run Configurations

- Do not rely on ad-hoc workspace-local run configurations for repo-standard commands.
- When a run configuration should be reusable across machines, store it as a project file under
  `.idea/runConfigurations/` or `.run/`.
- Use `$PROJECT_DIR$` as the default working directory for repo runbooks unless a command requires a
  narrower path explicitly.
- The tracked PyCharm template publishes shared project-file run configurations for IDE
  refresh/apply/check, fast policy/test loops, `mypy`, `ty`, `ruff`, and repo-local MCP
  install/smoke flows.
- Concrete entrypoints behind these shared configs include [`audit.py`][ref-9],
  [`apply.py`][ref-10],
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][ref-11],
  `packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py` ([source][ref-12]),
  [`packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py`][ref-13],
  [`packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py`][ref-14],
  [`packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py`][ref-15], and MCP
  install/smoke flows under [`packages/di-effect-tooling/src/di_effect_tooling/mcp/`][ref-16].
- The shared MCP install defaults intentionally follow the work-tracking policy in
  [`.config/tooling/repo/work_tracking.toml`][ref-17]. In the documented baseline, the canonical
  active path is local-first coordination with explicit GitLab projection, while retired tracker
  residue remains non-canonical and should be deleted rather than reactivated.
- When these files are written by an external sync step, PyCharm may not show them immediately until
  it reloads external changes for the project.

---

## Recovery and Reindex

- After applying updated `.iml` or inspection templates, prefer reopening the project or using
  **File | Repair IDE** before changing repo files again.
- Use Repair IDE actions in escalating order: rescan project indexes, reopen the project, drop
  shared indexes, then reindex the project.
- Use **Invalidate Caches** only when Repair IDE does not restore correct navigation or completion.
- If `Cannot find declaration to go to` persists after template sync, verify that `.idea/*.iml`
  contains the expected `sourceFolder` entries before treating it as a PyCharm cache failure.
- If `di-effect workspace ide apply --check` reports only `.idea/misc.xml` or the project `.iml`,
  treat that as likely IDE-authored drift first, not immediate template breakage. In this repo the
  known transient sources are PyCharm re-adding a `Black` component to `misc.xml` and one-off
  module-root rewrites that trim some `excludeFolder` entries. Re-apply once, then only relax sync
  policy if the same drift reproduces consistently after a project reopen or IDE action.
- If PyCharm recreates repo-root `.venv/` or `uv.lock`, rerun [`workspace/ide/sdk.py`][ref-18] and
  remove the residue after the SDK binding is back on the canonical pixi interpreter.

---

## Automation (Recommended)

Run the sync script to keep the tracked template aligned with SSOT:

- Template sync script:
  `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py`
  ([source][ref-19]) with `--ide-dir .config/ide/pycharm`
- Canonical template sync command: `di-effect workspace ide sync --ide-dir .config/ide/pycharm`
- Preferred apply path (cross-platform): [`apply.py`][ref-20] (`di-effect workspace ide apply`)
- `di-effect workspace ide apply` passes through `--ruff-mode`, `--ruff-path`, `--mypy-path`,
  `--run-on-save`, `--no-run-on-save`, and `--check`.

Optional overrides (env or flags):

- `DI_EFFECT_IDE_SDK_NAME` / `--sdk-name`: set the PyCharm SDK name (default:
  `Python {tool.di_effect.python.default} (di-effect)`).
- `DI_EFFECT_IDE_RUFF_PATH` / `--ruff-path`: set the global Ruff executable path.
- `DI_EFFECT_IDE_MYPY_PATH` / `--mypy-path`: set the Mypy executable path.
- `--ruff-mode project`: bind Ruff to the project SDK instead of global.
- `--run-on-save` / `--no-run-on-save`: toggle Ruff run on save.
- Policy gate: [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][ref-21]
  (`di-effect policy run`) runs the IDE sync check against
  [`.config/ide/pycharm/`](../../../.config/ide/pycharm/).
- Pre-commit: hook id `ide-settings-check` in
  [`.pre-commit-config.yaml`](../../../.pre-commit-config.yaml) runs
  `di-effect workspace ide sync --check --ide-dir .config/ide/pycharm`.

To apply the template locally after opening the project in PyCharm:

- `di-effect workspace ide sync --ide-dir .idea` ([`control.py`][ref-22])
- [`apply.py`][ref-23] via `di-effect workspace ide apply`

For multi-worktree development:

- Keep the primary checkout [`di-effect`](../../../AGENTS.md) window pinned to `dev`; do not switch
  that PyCharm project onto `task/*`, `master`, or other branches.
- If AI Chat or Junie is attached to that primary `di-effect` window, treat the session as
  coordination-only. For tracked repo changes, bootstrap or reopen the task worktree window and
  continue there instead of switching the primary checkout branch.
- Create task worktrees from the primary checkout with
  `di-effect repo task-worktree create <task-id> --ide-apply --open-pycharm`.
- Open each task worktree in its own PyCharm window. Treat that task-scoped window as the only place
  where branch-local implementation happens.
- Task-worktree creation initializes control-plane state by default. Add `--mcp-sync-local-clients`
  when the worktree needs the repo-local MCP client config set: `var/tools/mcp/agentic/mcp.json`,
  `.ai/mcp/mcp.json`, and `.junie/mcp/mcp.json`. Add `--mcp-ensure-venv` only when the task also
  needs a runnable MCP venv. If an older worktree is missing any of those files, run
  `di-effect workspace mcp sync-local-clients --profile agentic-memory` from that worktree before
  trusting AI Chat or Junie there.
- When multiple local task branches need cleanup, audit the backlog with
  `di-effect repo task-branch audit-closeout [--strict]`.
- When a task branch is ready for offline/local closure, run
  `di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]` instead of
  switching the primary checkout away from `dev`. Recommended command:
  `di-effect repo task-branch closeout task/<task-id> [--delete] [--promote-master]`
- When a task branch needs remote review, run
  `di-effect repo task-branch export-submit task/<task-id> --push` to create the canonical review
  candidate from local proof. Recommended command:
  `di-effect repo task-branch export-submit task/<task-id> --push`
- Branch role is not repurposed in place: `task/*` and `integration/*` stay local-only, and remote
  publication exists only by materializing `submit/*`.
- Open the remote merge request from `submit/<task-id>` into `dev`.
- Treat `di-effect repo task-branch integrate --push` as guarded automation or break-glass
  publication only, not the normal developer review path.
- After remote-reviewed work lands in local `dev`, run
  `di-effect repo task-branch closeout task/<task-id> [--delete]` for the same explicit cleanup
  path. When the task is already landed, the closeout flow skips replay and only retires or archives
  the remaining local task state.
- Keep `di-effect repo task-branch integrate`, `di-effect repo task-worktree retire`, and
  `di-effect repo task-branch archive-refs` for partial flows when you intentionally want proof,
  worktree retirement, or ref-only archival as separate expert-only steps.
- `di-effect repo task-branch integrate` materializes or reuses the canonical sibling integration
  worktree `../di-effect-integration-dev` on branch `integration/dev`.
- `integration/dev` is not a human feature branch. It is the serialized local landing zone used to
  hard-reset to the authoritative `dev` ref, replay finished `task/*` commits, and then fast-forward
  the primary `dev` checkout without repurposing that primary window.
- Local hooks now reject raw primary-checkout `commit`, `cherry-pick`, merge-commit, and rebase
  commit creation for tracked repo changes. Use the dedicated integration-worktree command instead
  of manual primary-checkout branch switching.
- Local hooks also reject direct publication of `task/*`, `integration/*`, `dev`, and `master` by
  default. Export `submit/*` for normal review publication.
- Do not use PyCharm Shelf as a hidden task buffer in either the primary or task-scoped windows. If
  `.idea/shelf` appears, use the tracked shelf-recovery workflow in
  `di-effect repo workspace recover-ide-shelf` from that checkout to archive/apply the hidden shelf
  into the correct task worktree first. Add `--drop-source --repair-primary` only after the recovery
  succeeds and you want the source shelf removed and the primary checkout returned to `dev`;
  repository guardrails will fail on hidden shelf state and `RUN-51` will not auto-delete it for
  you.
- If PyCharm is not on `PATH`, pass `--pycharm-launcher <path>` or set `DI_EFFECT_PYCHARM_LAUNCHER`
  / `PYCHARM_LAUNCHER`.

To audit local `.idea` drift without writing changes:

- `di-effect workspace ide sync --check --ide-dir .idea`
- `di-effect workspace ide apply --check`
- The check path now prints the exact out-of-date IDE files instead of only returning a generic
  drift message.

To converge AI Assistant / Junie baseline plus the remaining manual UI-only settings:

- `di-effect workspace ide apply --check`
- `di-effect workspace mcp sync-local-clients --profile agentic-memory --check`
- Shared PyCharm run configurations expose IDE template apply/check plus repo-local MCP projection
  sync and render validation flows.
- The tracked convergence path validates the repo-owned AI baseline
  ([`.aiignore`](../../../.aiignore), tracked AI rules, Junie guidance, Junie technologies, and
  shared AI/MCP run configurations), then validates or syncs repo-local MCP clients.
- Use `di-effect repo check mcp render --profile agentic-memory` to validate the active worktree's
  project-local MCP runtime shape after sync. See also
  [MCP runtime guidance](../../../tools/mcp/README.md).

---

## Quick Checklist

- Ruff Format enabled for Reformat.
- Ruff import optimization enabled; PyCharm import optimizer disabled.
- MyPy uses [`pyproject.toml`](../../../pyproject.toml) and the same interpreter as CLI.
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability` `py36.py`
  ([source][ref-24]) ([RUN-06](runbook-registry.md)) remains the canonical Python 3.6 compatibility
  gate.
- Shared run configurations use project files and default to `$PROJECT_DIR$`.

---

## AI Chat and Junie

### Shared repo baseline

- The tracked PyCharm template now also manages
  [`.config/ide/pycharm/junie.xml`](../../../.config/ide/pycharm/junie.xml); applying the template
  points Junie project guidance at [AGENTS.md](../../../AGENTS.md) instead of a narrower guidelines
  file.
- [`.config/ide/pycharm/junie.xml`](../../../.config/ide/pycharm/junie.xml) sync intentionally
  enforces only the repo-owned `guidelinesPath`; it preserves developer-local interaction settings
  such as question frequency instead of hard-coding them in the shared template.
- The tracked PyCharm template also manages
  [`.config/ide/pycharm/JunieProjectTechnologies.xml`][ref-25]; the current repo baseline keeps
  Junie explicitly aligned to Python as the primary implementation language.
- [`.aiignore`](../../../.aiignore) defines the default AI exclusion boundary for generated state,
  caches, local IDE files, and machine-specific MCP config.
- [`.aiassistant/rules/repo-baseline.md`](../../../.aiassistant/rules/repo-baseline.md) is a thin AI
  Assistant adapter that points back to canonical repo instructions in
  [AGENTS.md](../../../AGENTS.md) instead of introducing a second source of truth.
- [`.aiassistant/rules/self-review.md`](../../../.aiassistant/rules/self-review.md) is the
  repo-default rule file to use from the AI Assistant **Path to rules for AI Self-Review** setting.
- [`.aiassistant/rules/README.md`](../../../.aiassistant/rules/README.md) documents the recommended
  scoped AI Assistant rule pack for Python implementation, docs governance, OpenSpec work, and MCP
  tooling paths.
- Shared run configurations now include canonical MCP projection sync, render validation, and
  OpenSpec service-evidence checks, so the IDE can refresh agent tooling without remembering retired
  client-specific wrappers.
- Project-local MCP truth for one checkout is the repo-local client set
  `var/tools/mcp/agentic/mcp.json`, `.ai/mcp/mcp.json`, and `.junie/mcp/mcp.json`. Treat them as
  worktree-local runtime state, not as files that can be copied across sibling worktrees or replaced
  by `~/.config/agentic/mcp.json`, `~/.ai/mcp/mcp.json`, or `~/.junie/mcp/mcp.json`.
- The repo-default MCP refresh profile for PyCharm AI Chat and Junie is the profile mapped from the
  canonical local provider in [`.config/tooling/repo/work_tracking.toml`][ref-26]. In the current
  policy this resolves to `agentic-memory`.
- Use the policy-mapped GitLab projection profile only when the workflow explicitly needs GitLab
  work-tracking MCP. In the current policy this resolves to `agentic-team`.
- `di-effect workspace ide apply --check` and
  `di-effect workspace mcp sync-local-clients --profile agentic-memory --check` are the canonical
  convergence checks for AI-specific shared baseline files and repo-local MCP projections.

### Intentionally local-only AI state

- Do not treat `.idea/CIAidSettingsState.xml`, `.idea/copilot.data.migration.ask2agent.xml`, or
  `.idea/workspace.xml` as shared repo truth. In current PyCharm builds these files reflect plugin
  runtime state, migration markers, or user/workspace-local history rather than stable project
  policy.
- Keep provider selection, API keys, Prompt Library content, code completion mode, next edit
  suggestion behavior, semantic indexing preference, question frequency, and Brave mode / Action
  Allowlist choices as user-level settings unless the repo is only documenting a recommended local
  setup.
- The shared IDE runtime reads a small subset of those user-level files only to report current
  effective values; it does not treat them as tracked repo policy and it does not overwrite them.

### Recommended local AI defaults

- Junie model: prefer the default recommended model unless you have a measured latency/quality/cost
  reason to pin a specific model.
- AI Assistant MCP auto-enable: keep automatic enablement for new or changed servers on, so local
  MCP refreshes do not silently stop short of IDE availability.
- PyCharm MCP server: keep the server enabled if you actively use external agents against the IDE,
  but prefer Action Allowlist over Brave mode when safety matters more than frictionless execution.
- Prompt Library: keep a small set of custom prompts for recurring repo workflows instead of
  repeatedly pasting long setup prompts into chat history.

### One-time AI Assistant project settings

- Enable **Project rules** in AI Assistant project settings.
- Add or open [`.aiassistant/rules/repo-baseline.md`](../../../.aiassistant/rules/repo-baseline.md),
  then mark it as **Always** for repo-wide behavior unless you intentionally want narrower
  file-pattern scoping.
- Recommended file-pattern attachments:

  - [`.aiassistant/rules/python-implementation.md`][ref-27] -> `packages/**` rooted at
    [`packages/`](../../../packages/), command registry surfaces rooted in
    [`packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/commands/`][ref-28], `tests/**`
    rooted at [`tests/`](../../../tests/), plus [`conftest.py`](../../../conftest.py) and
    [`sitecustomize.py`](../../../sitecustomize.py)
  - [`.aiassistant/rules/docs-governance.md`][ref-29] -> `docs/**` rooted at
    [`docs/`](../../README.md), `rules/**` rooted at [`rules/`](../../../rules/README.md)
  - [`.aiassistant/rules/openspec-workflow.md`][ref-30] -> `openspec/**` rooted at
    [`openspec/`](../../../openspec/)
  - [`.aiassistant/rules/mcp-tooling.md`](../../../.aiassistant/rules/mcp-tooling.md) ->
    `.config/tooling/mcp/**` rooted at [`.config/tooling/mcp/`](../../../.config/tooling/mcp/),
    `tools/mcp/**` rooted at [`tools/mcp/`](../../../tools/mcp/README.md), `.ai/mcp/**` rendered via
    `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration`
    `projections/local_clients.py` ([source][ref-31]), and
    `packages/di-effect-tooling/src/di_effect_tooling/mcp/**` rooted at
    [`packages/di-effect-tooling/src/di_effect_tooling/mcp/`][ref-32]

- If you add more rule files in a follow-up change, prefer **By file patterns** for language- or
  subtree-specific guidance and use **By model decision** only for narrowly scoped conditional
  rules.
- Point **Path to rules for AI Self-Review** at
  [`.aiassistant/rules/self-review.md`](../../../.aiassistant/rules/self-review.md).
- Enable **Usage restrictions from [`.aiignore`](../../../.aiignore)** so AI Chat and related
  features skip noisy local state by default.
- Keep **Codebase mode** enabled for repo-wide questions; disable it only for very narrow prompts
  where full semantic retrieval adds noise.
- When Codebase mode is off or the default retrieval is too broad, attach context explicitly with
  `@file`, `@folder`, `@selection`, `@problems`, `@localChanges`, or the **Add attachment** action.
- If AI Chat starts trimming large attachments, raise the message trimming threshold or attach a
  narrower folder/file set instead of sending the whole repo.
- In **Settings | Tools | AI Assistant | Model Context Protocol (MCP)**, keep repo-specific MCP
  servers at **Project** level and enable **Automatically enable new and changed MCP servers**.
- Use the shared MCP run configurations to sync and smoke-test the active worktree's repo-local MCP
  client projections before assuming broken chat behavior is a model issue. Use the home client
  smoke commands only when you are debugging fallback client state outside the project-local paths.
- For repo-local runtime truth, prefer `di-effect repo check mcp render --profile agentic-memory`
  together with `di-effect workspace ide apply --check`; the repo surfaces inject the repo
  `PYTHONPATH` and keep worktree-local MCP/runtime drift visible.
- MCP render validation is worktree-first: healthy repo-local MCP client projections under
  `var/tools/mcp/agentic`, `.ai`, and `.junie` are the required truth, while home client fallback
  configs remain outside repository truth.
- If `di-effect repo check mcp render --profile agentic-memory` or repo-local sync checks report
  stale MCP configs, refresh with
  `di-effect workspace mcp sync-local-clients --profile agentic-memory`.
- If the one-command refresh still fails or you need a narrower repair path, run:

```bash
di-effect workspace mcp sync-local-clients --profile agentic-memory --ensure-venv
di-effect workspace mcp sync-local-clients --profile agentic-memory
di-effect repo check mcp render --profile agentic-memory
di-effect repo check mcp service-evidence --service openspec --any-age
```

### One-time Junie project settings

- Prefer using **Junie inside AI Chat** as the default entrypoint; install or keep the separate
  Junie tool window only if you specifically want a dedicated sidebar workflow.
- Keep the Junie guidelines path aligned to [AGENTS.md](../../../AGENTS.md).
- Keep **Enabled technologies** aligned to the repo's primary implementation language(s). For this
  repo, the tracked baseline is Python via
  [`.config/ide/pycharm/JunieProjectTechnologies.xml`][ref-33]; treat YAML, Markdown, Shell, and
  JSON as supporting context files unless the Junie UI exposes them as explicit tech toggles in your
  IDE build.
- Enable **Semantic indexing** when you want faster semantic retrieval on a large repo; leave it off
  only if indexing cost matters more than retrieval quality.
- The shared template intentionally does not lock **Question frequency**. Keep the default question
  rate for accuracy on complex tasks; switch to the lowest-interruption setting only when autonomy
  matters more than clarification.
- Prefer **Ask** mode for analysis and **Code** mode for implementation; use **Auto** only when you
  explicitly want Junie to choose the mode.
- Prefer **Action Allowlist** over full **Brave mode**. It is the safer default for reducing
  confirmation noise without granting blanket autonomy.
- Use the shared Junie MCP install + smoke run configurations after MCP-related env changes.

### Model and tooling choices

- For Junie, prefer the default recommended model selection unless you have a measured reason to pin
  a specific model/provider.
- Keep **JetBrains AI** activated if you want the full AI Assistant feature set even when you also
  use third-party models.
- If you use an OpenAI-compatible provider in AI Assistant, enable **Tool calling** so MCP-backed
  chat actions remain available.
- Treat BYOK-only setups as a tradeoff: they can work for chat and some agent flows, but JetBrains
  documents that **Code completion** and **Next edit suggestions** depend on proprietary JetBrains
  models and are unavailable in pure BYOK mode.
- Treat local models as a second tradeoff: they can be assigned to AI Assistant features, but local
  models do not support invoking configured MCP tools.
- If you add Junie MCP servers, keep the config sanitized and project-portable; do not copy
  machine-local secrets or absolute-path-only configs into tracked project files.

### Optional UX Upgrades

- Use **Prompt Library** for repeated repo tasks such as “review selected diff”, “explain failing
  test”, or “draft follow-up implementation plan”. Prefer prompts that wait for additional user
  input so you can attach task-specific context before sending.
- Enable AI cloud completion for the core repo file types you edit most often. A pragmatic baseline
  here is Python, YAML, JSON, Markdown, plus **AI Chat Input**.
- Keep code completion on **Focused** mode unless you explicitly want broader speculative
  suggestions.
- Enable **Next edit suggestions** for Python. Turn on **Preview instantly** if you want lower
  friction; enable **Chain suggestions** only if you are comfortable with more aggressive follow-up
  edits after each accepted change.
- If you install ACP-compatible agents inside AI Chat, enable **Pass custom MCP servers** so those
  agents can reuse the same repo MCP surface. Enable the IntelliJ / IDE MCP surface only when you
  intentionally want those agents to drive IDE tools.

### Recommended Daily Profile

- **AI Chat**: Codebase mode on, [`.aiignore`](../../../.aiignore) on, repo baseline rule =
  **Always**, self-review rule path set, project-level MCP auto-enable on.
- **Junie**: use AI Chat entrypoint, [AGENTS.md](../../../AGENTS.md) as guidelines path, Ask for
  exploration, Code for implementation, default question rate unless you explicitly want low
  interruption, Action Allowlist before Brave mode, semantic indexing on for large-repo work.
- **Models**: JetBrains AI active for full functionality; add third-party or OpenAI-compatible
  models only when you have a concrete cost/privacy/performance reason.

[ref-1]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-10]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-11]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
[ref-12]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py
[ref-13]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py
[ref-14]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py
[ref-15]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py
[ref-16]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/
[ref-17]: ../../../.config/tooling/repo/work_tracking.toml
[ref-18]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-19]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-2]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-20]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-21]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
[ref-22]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-23]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-24]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/py36.py
[ref-25]: ../../../.config/ide/pycharm/JunieProjectTechnologies.xml
[ref-26]: ../../../.config/tooling/repo/work_tracking.toml
[ref-27]: ../../../.aiassistant/rules/python-implementation.md
[ref-28]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/commands/
[ref-29]: ../../../.aiassistant/rules/docs-governance.md
[ref-3]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py
[ref-30]: ../../../.aiassistant/rules/openspec-workflow.md
[ref-31]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/projections/local_clients.py
[ref-32]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/
[ref-33]: ../../../.config/ide/pycharm/JunieProjectTechnologies.xml
[ref-4]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-5]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/py36.py
[ref-6]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/py36.py
[ref-7]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py
[ref-8]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-9]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
