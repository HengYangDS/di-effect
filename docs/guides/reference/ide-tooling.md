# IDE Tooling Alignment (PyCharm + Ruff + Mypy)

- **Status**: Active
- **Last Updated**: 2026-03-26
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Goals

- Ensure IDE reformat output matches CLI (`ruff format`).
- Ensure IDE lint/type warnings match CLI gates (Ruff + Mypy).
- Keep Python 3.6+ compatibility while defaulting dev to Python 3.12.

---

## SSOT Sources

- `pyproject.toml` is the single source of truth for lint/format/type config.
- `.editorconfig` is the source of truth for indentation and line endings.
- `.config/ide/pycharm` stores the tracked PyCharm template (generated from SSOT).
- The template also normalizes core project metadata such as module linkage and VCS root mapping.
- `run_ide_apply` and `sync_ide_settings.py --ide-dir .idea` treat the tracked template as the source
  for dedicated shared PyCharm files such as Ruff, Mypy, code style, and inspection profiles, so
  local drift in those files is overwritten on apply.
- Runbooks: `docs/guides/reference/runbook-registry.md` (RUN-90..92).

---

## PyCharm Baseline (Project Level)

- Set the project interpreter to Python 3.12 (default dev version).
- Ensure the project/module SDK resolves to a real local interpreter. `sync_ide_settings.py` only
  syncs the SDK name reference; it does not provision interpreters on the machine.
- Do not rely on PyCharm language level for Python 3.6 compatibility. Current PyCharm releases
  support Python 3.9+ syntax in the IDE; use RUN-06 as the canonical Python 3.6 syntax gate.
- Optional hardening: the tracked template ships an additional inspection profile named
  `Python 3.6 Compatibility` that enables `PyCompatibilityInspection` for Python 3.6. It is
  intentionally not the default profile because it adds IDE-only warnings beyond CLI parity.
- Enable EditorConfig support so `.editorconfig` is enforced.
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
- Ensure Ruff uses project configuration (`pyproject.toml`).
- Prefer a single global Ruff executable pinned to the repo version for cross-project consistency.
- If using a project environment, keep the Ruff version aligned to SSOT.

This guarantees IDE Reformat == `python -m ruff format`.

Note: Ruff only supports Python 3.7+ syntax; runtime compatibility remains 3.6. Use the Python 3.6
syntax gate (RUN-06) for enforcement.

---

## Mypy Integration (Type Check)

- Use `pyproject.toml` for MyPy settings.
- Use the project interpreter, or set `DI_EFFECT_MYPY_PYTHON` to a Python with mypy installed.
- Run type checks from the IDE using the same interpreter as the CLI.
- CLI equivalent: `python -m scripts.run.run_mypy` (RUN-90).

---

## Inspection Parity Profiles

PyCharm has many inspections that can add extra warnings beyond Ruff/Mypy. To avoid mismatches,
create a dedicated inspection profile:

### Repo standard (strict parity required)

- Disable all inspections except Ruff and Mypy.
- This removes IDE-only warnings so the IDE matches CLI gates exactly.
- `sync_ide_settings.py` enforces this for the Project Default profile.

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
- Use `$PROJECT_DIR$` as the default working directory for repo runbooks unless a command requires
  a narrower path explicitly.
- The tracked PyCharm template currently publishes shared project-file run configurations for
  `python -m scripts.run.run_ide_apply`, `python -m scripts.run.run_policy --mode fast`,
  `python -m scripts.run.run_policy --mode fast --changed-only`,
  `python -m scripts.run.run_mypy --no-daemon`,
  `python -m scripts.run.run_tests --fast`,
  `python -m scripts.run.run_changed_tests --working-tree-scope`,
  `python -m di_effect_tooling.mcp install --clients ai --profile agentic-memory --skip-pycharm`,
  `python -m di_effect_tooling.mcp smoke --use-ai-config`,
  `python -m di_effect_tooling.mcp install --clients junie --profile agentic-memory --skip-pycharm`,
  `python -m di_effect_tooling.mcp smoke --use-junie-config`,
  `python -m di_effect_tooling.mcp doctor`,
  `python -m scripts.run.run_ty`,
  `python -m ruff check ...`, and `python -m ruff format --check ...`.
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

---

## Automation (Recommended)

Run the sync script to keep the tracked template aligned with SSOT:

- `python -m scripts.sync.sync_ide_settings --ide-dir .config/ide/pycharm`
- `just ide-sync` (justfile shortcut; syncs the template)
- `just ide-apply` (justfile shortcut; applies the template to `.idea`)
- Preferred apply path (cross-platform): `python -m scripts.run.run_ide_apply`
- `python -m scripts.run.run_ide_apply` passes through `--ruff-mode`, `--ruff-path`, `--mypy-path`,
  `--run-on-save`, and `--no-run-on-save`.

Optional overrides (env or flags):

- `DI_EFFECT_IDE_SDK_NAME` / `--sdk-name`: set the PyCharm SDK name (default:
  `Python {tool.di_effect.python.default} (di-effect)`).
- `DI_EFFECT_IDE_RUFF_PATH` / `--ruff-path`: set the global Ruff executable path.
- `DI_EFFECT_IDE_MYPY_PATH` / `--mypy-path`: set the Mypy executable path.
- `--ruff-mode project`: bind Ruff to the project SDK instead of global.
- `--run-on-save` / `--no-run-on-save`: toggle Ruff run on save.
- Policy gate: `python -m scripts.run.run_policy` runs the IDE sync check against
  `.config/ide/pycharm`.
- Pre-commit: hook id `ide-settings-check` runs
  `sync_ide_settings.py --check --ide-dir .config/ide/pycharm`.
- justfile check: `just ide-check` (equivalent to SSOT-29; checks the template).

To apply the template locally after opening the project in PyCharm:

- `just ide-apply`
- `python -m scripts.sync.sync_ide_settings --ide-dir .idea`
- `python -m scripts.run.run_ide_apply`

---

## Quick Checklist

- Ruff Format enabled for Reformat.
- Ruff import optimization enabled; PyCharm import optimizer disabled.
- MyPy uses `pyproject.toml` and the same interpreter as CLI.
- RUN-06 remains the canonical Python 3.6 compatibility gate.
- Shared run configurations use project files and default to `$PROJECT_DIR$`.


---
## AI Chat and Junie

### Shared repo baseline

- The tracked PyCharm template now also manages `junie.xml`; applying the template points Junie
  project guidance at `AGENTS.md` instead of a narrower guidelines file.
- `.aiignore` defines the default AI exclusion boundary for generated state, caches, local IDE
  files, and machine-specific MCP config.
- `.aiassistant/rules/repo-baseline.md` is a thin AI Assistant adapter that points back to
  canonical repo instructions in `AGENTS.md` instead of introducing a second source of truth.
- `.aiassistant/rules/self-review.md` is the repo-default rule file to use from the AI Assistant
  **Path to rules for AI Self-Review** setting.
- Shared run configurations now include AI Assistant / Junie MCP install + smoke flows and MCP
  doctor, so the IDE can refresh agent tooling without remembering `just` targets.

### One-time AI Assistant project settings

- Enable **Project rules** in AI Assistant project settings.
- Add or open `.aiassistant/rules/repo-baseline.md`, then mark it as **Always** for repo-wide
  behavior unless you intentionally want narrower file-pattern scoping.
- Point **Path to rules for AI Self-Review** at `.aiassistant/rules/self-review.md`.
- Enable **Usage restrictions from `.aiignore`** so AI Chat and related features skip noisy local
  state by default.
- Keep **Codebase mode** enabled for repo-wide questions; disable it only for very narrow prompts
  where full semantic retrieval adds noise.
- Use the shared MCP run configurations to install and smoke-test the home AI Assistant config
  before assuming broken chat behavior is a model issue.

### One-time Junie project settings

- Keep the Junie guidelines path aligned to `AGENTS.md`.
- Verify **Enabled technologies** includes the languages that matter in this repo, especially
  Python, YAML, Markdown, Shell, and JSON if Junie does not auto-detect them correctly.
- Keep **Question frequency** at the current autonomous setting only if low-interruption execution
  is more important than clarification; otherwise switch back to the default question rate.
- Prefer **Ask** mode for analysis and **Code** mode for implementation; use **Auto** only when
  you explicitly want Junie to choose the mode.
- Use the shared Junie MCP install + smoke run configurations after MCP-related env changes.

### Model and tooling choices

- For Junie, prefer the default **Auto** model selection unless you have a measured reason to pin a
  specific model/provider.
- If you use third-party models for AI Assistant or Junie, prefer providers/models with tool
  calling support so chat actions, agent flows, and MCP integrations remain available.
- If you add Junie MCP servers, keep the config sanitized and project-portable; do not copy
  machine-local secrets or absolute-path-only configs into tracked project files.
