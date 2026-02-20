# Runbook Registry

- **Status**: Active
- **Last Updated**: 2026-02-20
- **Reference map**: [data platform SSOT](../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

**Reference guide** | canonical run/test commands (SSOT)

Back: [README.md](README.md)

---

## Scope

- Single source for command invocations referenced by docs and scripts.
- Commands assume repo root unless stated otherwise.
- Use this registry for the exact CLI forms; other docs focus on intent.
- Evidence directories may include `assumptions.json` when defaults are applied.

---

## Evidence Assumptions

When a script applies safe defaults without confirmation, it records the choice
in `assumptions.json` under the evidence directory. Treat entries with
`revisit=true` as items that need follow-up configuration or explicit flags.
See `09_AUTONOMOUS_EXECUTION.md` for the protocol and assumption schema.

---

## CLI Inventory (Auto)

<!-- CLI-INVENTORY:START -->
| Command | Purpose | Source |
| --- | --- | --- |
| `python -m scripts.benchmarks.baseline` | Manage benchmark baseline snapshots. | `scripts/benchmarks/baseline.py` |
| `python -m scripts.benchmarks.compare` | Compare benchmark results against baseline. | `scripts/benchmarks/compare.py` |
| `python -m scripts.checks.check_cli_completions` | Check that CLI completion scripts are up to date. | `scripts/checks/check_cli_completions.py` |
| `python -m scripts.checks.check_cli_config` | Check CLI scripts for config option wiring. | `scripts/checks/check_cli_config.py` |
| `python -m scripts.checks.check_cli_framework` | Ensure repo CLI scripts do not use argparse. | `scripts/checks/check_cli_framework.py` |
| `python -m scripts.checks.check_cli_smoke` | Smoke test CLI scripts by running --help (and --version when available). | `scripts/checks/check_cli_smoke.py` |
| `python -m scripts.checks.check_diff_coverage` | Check coverage on changed lines using a coverage JSON report. | `scripts/checks/check_diff_coverage.py` |
| `python -m scripts.checks.check_doc_anchors` | Check internal markdown anchor links in docs/ssot. | `scripts/checks/check_doc_anchors.py` |
| `python -m scripts.checks.check_doc_naming` | Validate SSOT doc naming conventions. | `scripts/checks/check_doc_naming.py` |
| `python -m scripts.checks.check_doc_registry` | Validate REGISTRY coverage and consistency. | `scripts/checks/check_doc_registry.py` |
| `python -m scripts.checks.check_mermaid_label_len` | Scan Markdown files for Mermaid labels longer than a threshold. | `scripts/checks/check_mermaid_label_len.py` |
| `python -m scripts.checks.check_module_layout` | Fail if module layout rules are violated in key paths. | `scripts/checks/check_module_layout.py` |
| `python -m scripts.checks.check_optional_dependencies` | Validate optional() usage against package optional-dependencies. | `scripts/checks/check_optional_dependencies.py` |
| `python -m scripts.checks.check_optional_extras` | Validate optional dependency groups for SSOT/MECE. | `scripts/checks/check_optional_extras.py` |
| `python -m scripts.checks.check_pyproject_layout` | Check pyproject. | `scripts/checks/check_pyproject_layout.py` |
| `python -m scripts.checks.check_superseded_adr_refs` | Fail if superseded ADRs are referenced without annotation. | `scripts/checks/check_superseded_adr_refs.py` |
| `python -m scripts.checks.check_typevar_imports` | Lint script to ensure canonical TypeVars are imported from types. | `scripts/checks/check_typevar_imports.py` |
| `python -m scripts.checks.validate_policy_registry` | Validate the policy registry TOML. | `scripts/checks/validate_policy_registry.py` |
| `python -m scripts.env.bootstrap_env` | Print environment bootstrap commands for common tooling. | `scripts/env/bootstrap_env.py` |
| `python -m scripts.generate.generate_completions` | Generate shell completion scripts for repo CLI apps. | `scripts/generate/generate_completions.py` |
| `python -m scripts.generate.generate_dev_requirements` | Generate requirements-dev. | `scripts/generate/generate_dev_requirements.py` |
| `python -m scripts.generate.generate_optional_requirement_groups` | Generate grouped optional requirement files (pydantic split). | `scripts/generate/generate_optional_requirement_groups.py` |
| `python -m scripts.generate.generate_package_requirements` | Generate package requirements. | `scripts/generate/generate_package_requirements.py` |
| `python -m scripts.generate.generate_policy_appendix` | Generate the policy appendix table from the registry. | `scripts/generate/generate_policy_appendix.py` |
| `python -m scripts.generate.generate_pyproject_layout` | Generate canonical pyproject. | `scripts/generate/generate_pyproject_layout.py` |
| `python -m scripts.maintenance.add_doc_dates` | Add 'Last Updated' field to documents missing it. | `scripts/maintenance/add_doc_dates.py` |
| `python -m scripts.maintenance.autonomous_evolve` | Run an unattended auto-repair and evolution cycle. | `scripts/maintenance/autonomous_evolve.py` |
| `python -m scripts.maintenance.clean_artifacts` | Clean legacy artifacts from the repository root. | `scripts/maintenance/clean_artifacts.py` |
| `python -m scripts.maintenance.fix_doc_format` | Fix common documentation formatting issues. | `scripts/maintenance/fix_doc_format.py` |
| `python -m scripts.maintenance.normalize_module_layout` | Normalize module layout section ordering and divider spacing. | `scripts/maintenance/normalize_module_layout.py` |
| `python -m scripts.maintenance.normalize_tools_state` | Normalize tool state from tools/ into var/tools. | `scripts/maintenance/normalize_tools_state.py` |
| `python -m scripts.maintenance.normalize_var_layout` | Normalize var/ layout into canonical subdirectories. | `scripts/maintenance/normalize_var_layout.py` |
| `python -m scripts.maintenance.summarize_assumptions` | Summarize assumption logs from evidence directories. | `scripts/maintenance/summarize_assumptions.py` |
| `python -m scripts.migrate_research` | Migrate research directory to new structure. | `scripts/migrate_research.py` |
| `python -m scripts.ops.airflow_ops` | Airflow docker-compose helper for pause/trigger/clean operations. | `scripts/ops/airflow_ops.py` |
| `python -m scripts.run.run_changed_tests` | Run tests based on git changes. | `scripts/run/run_changed_tests.py` |
| `python -m scripts.run.run_daily_snapshots` | Run daily evidence snapshots for policy and data platform golden path. | `scripts/run/run_daily_snapshots.py` |
| `python -m scripts.run.run_data_platform_examples` | Run data platform example scripts with the repo PYTHONPATH. | `scripts/run/run_data_platform_examples.py` |
| `python -m scripts.run.run_data_platform_golden_path` | Run the data platform golden path scenario. | `scripts/run/run_data_platform_golden_path.py` |
| `python -m scripts.run.run_docs` | Build documentation with Sphinx. | `scripts/run/run_docs.py` |
| `python -m scripts.run.run_examples` | Run example scripts with the repo PYTHONPATH. | `scripts/run/run_examples.py` |
| `python -m scripts.run.run_ide_apply` | Apply the tracked PyCharm template to a local IDE settings directory. | `scripts/run/run_ide_apply.py` |
| `python -m scripts.run.run_integration_stack` | Manage the integration docker compose stack. | `scripts/run/run_integration_stack.py` |
| `python -m scripts.run.run_integration_suite` | Run integration stack and connector tests. | `scripts/run/run_integration_suite.py` |
| `python -m scripts.run.run_legacy_matrix` | Run a fast Python 3. | `scripts/run/run_legacy_matrix.py` |
| `python -m scripts.run.run_matrix_tests` | Run test matrix across multiple Python versions. | `scripts/run/run_matrix_tests.py` |
| `python -m scripts.run.run_mutation_tests` | Run mutation tests using mutmut (optional). | `scripts/run/run_mutation_tests.py` |
| `python -m scripts.run.run_mypy` | Run mypy with SSOT Python target. | `scripts/run/run_mypy.py` |
| `python -m scripts.run.run_policy` | Run policy gates for SSOT alignment and dependency hygiene. | `scripts/run/run_policy.py` |
| `python -m scripts.run.run_tests` | Cross-platform test runner for di-effect. | `scripts/run/run_tests.py` |
| `python -m scripts.run.run_wsgi_service` | Run or smoke-test the WSGI service example with repo PYTHONPATH. | `scripts/run/run_wsgi_service.py` |
| `python -m scripts.sync.sync_cli_inventory` | Sync CLI inventory block in the runbook registry. | `scripts/sync/sync_cli_inventory.py` |
| `python -m scripts.sync.sync_ide_settings` | Sync PyCharm IDE settings from SSOT (template in config/ide/pycharm). | `scripts/sync/sync_ide_settings.py` |
| `python -m scripts.sync.sync_package_build_targets` | Sync Hatch wheel build targets in package pyproject. | `scripts/sync/sync_package_build_targets.py` |
| `python -m scripts.sync.sync_package_metadata` | Sync package metadata fields from di-effect-core across packages. | `scripts/sync/sync_package_metadata.py` |
| `python -m scripts.sync.sync_package_metadata_policy` | Sync package metadata policy extras tables from packages/*/pyproject. | `scripts/sync/sync_package_metadata_policy.py` |
| `python -m scripts.sync.sync_tooling_lists` | Sync tooling package lists in the root pyproject. | `scripts/sync/sync_tooling_lists.py` |
| `python -m scripts.sync.update_design_doc_counts` | Update design-doc line counts in docs/ssot README and core status. | `scripts/sync/update_design_doc_counts.py` |
| `python -m tools.data_map.scripts.run_local` | Cross-platform runner for local data map snapshots. | `tools/data_map/scripts/run_local.py` |
| `python -m tools.dolphinscheduler.flows.quant_daily_export` | Export a fine-grained DolphinScheduler payload from PipelineSpec. | `tools/dolphinscheduler/flows/quant_daily_export.py` |
<!-- CLI-INVENTORY:END -->

---

## Environment Setup

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| ENV-00 | `python -m scripts.env.bootstrap_env --tool uv` | Print setup commands | stdout | Use `--tool conda\|poetry\|pip\|all`; add `--apply` to execute. Optional: `--python`, `--venv-dir`, `--poetry-dir`. |
| ENV-01 | `conda env create -f environment.yml` | Create base dev env | conda env `di-effect` | Activate with `conda activate di-effect`. |
| ENV-02 | `uv venv var/venvs/dev` | Create uv-managed venv | `var/venvs/dev/` | Follow with `uv pip sync requirements-dev.lock`. |
| ENV-03 | `uv pip sync requirements-dev.lock` | Sync dev deps via uv | venv site-packages | Run inside `var/venvs/dev` or pass `--python`. |
| ENV-04 | `pip install -r requirements-dev.txt` | Baseline dev deps | venv site-packages | Use when uv/conda are unavailable. Generated from pyproject SSOT (`tool.di_effect.dev_requirements`). |
| ENV-05 | `pip install -e packages/di-effect-dataeng[great_expectations]` | Install Great Expectations adapter | venv site-packages | Optional data quality engine. |
| ENV-06 | `pip install -e packages/di-effect-dataeng[soda]` | Install Soda Core adapter | venv site-packages | Optional data quality engine. |
| ENV-07 | `pip install -e packages/di-effect-governance[datahub]` | Install DataHub governance adapter | venv site-packages | Requires DataHub for emit. |
| ENV-08 | `pip install poetry` | Install Poetry | venv site-packages | Use when CI or local flows rely on Poetry. |
| ENV-09 | `poetry install --with dev` | Install dev deps via Poetry | project venv | Run after ENV-08. |
| ENV-10 | `pip install di-effect-core` | Install core package | venv site-packages | Use for consumer quick start. |
| ENV-11 | `pip install di-effect-core[all]` | Install core package with extras | venv site-packages | Optional capabilities. |
| ENV-12 | `pip install -e packages/di-effect-core` | Editable core install | venv site-packages | Run from repo root. |
| ENV-13 | `pip install -e packages/di-effect-compat[immutables]` | Install immutables fast path | venv site-packages | Optional MapBackend acceleration. |
| ENV-14 | `python -m venv var/venvs/dev` | Create stdlib venv | `var/venvs/dev/` | Activate before installing deps. |
| ENV-15 | `python -m pip install --upgrade pip` | Upgrade pip | venv site-packages | Run inside the venv. |
| ENV-17 | `pip install -r requirements-optional-pydantic2.txt` | Install pydantic>=2 optional deps | venv site-packages | Use ENV-18 when pydantic<2 is required. Generated from pyproject (not SSOT). |
| ENV-18 | `pip install -r requirements-optional-pydantic1.txt` | Install pydantic<2 optional deps | venv site-packages | Use when pydantic2 is unavailable. Generated from pyproject (not SSOT). |
| ENV-19 | `python -m pip install pre-commit` | Install pre-commit | venv site-packages | Optional tooling; pair with RUN-95/RUN-96. |

---

## Policy + Quality Gates

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-01 | `python -m scripts.run.run_policy` | Full policy gate run (SSOT + deps + docs) | stdout | Use for release readiness and SSOT verification; add `--evidence-tag <tag>` to write `var/evidence/<tag>/policy-gates.log`. Use `--changed-only` or `--fast` to run gates impacted by git changes; pass `--base`/`--head` to control the diff; add `--list` to preview the gate set without running (`--json` for machine-readable output). |
| RUN-02 | `python -m scripts.checks.check_dependency_consistency` | Dependency version consistency gate | stdout | Ensures version specs exist and align across packages. |
| RUN-02B | `python -m scripts.checks.check_dependency_floor` | Dependency floor gate | stdout | Ensures requirements files specify minimum versions. |
| RUN-02C | `python -m scripts.checks.check_pyproject_layout` | pyproject layout gate | stdout | Ensures canonical section ordering and dependency grouping. |
| RUN-03 | `python -m scripts.checks.check_package_metadata` | Package metadata consistency gate | stdout | Checks version/requires-python/license/readme/authors/build-system. |
| RUN-04 | `python -m scripts.checks.check_optional_dependencies` | Optional dependency usage gate | stdout | Verifies optional imports align with extras. |
| RUN-05 | `python -m scripts.checks.check_optional_extras` | Optional extras group gate | stdout | Ensures SSOT/MECE optional groups. |
| RUN-06 | `python -m scripts.checks.check_py36_compat` | Python 3.6 syntax gate | stdout | Validates compatibility with Python 3.6. |
| RUN-07 | `python -m scripts.checks.check_diff_coverage` | Diff coverage gate | stdout | Requires `coverage.json`; uses `DI_EFFECT_DIFF_BASE` or upstream. |
| RUN-08 | `python -m scripts.checks.check_package_build_targets` | Package build target consistency gate | stdout | Run after package renames or src layout changes; required before release. |
| RUN-09 | `python -m scripts.run.run_daily_snapshots --evidence-tag <tag>` | Daily evidence snapshot (policy + golden path) | `var/evidence/<tag>/` + `var/artifacts/golden_path/` | Add `--include-examples` for data-platform PoCs; `--include-e2e` requires integration env; use `--snapshot-id` to align artifacts. |

---

## SSOT Checks (Direct)

RUN-01 executes the full gate set; use the commands below for targeted checks and maintenance.

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| SSOT-01 | `python -m scripts.checks.check_doc_anchors` | Doc anchor validation | stdout |  |
| SSOT-02 | `python -m scripts.checks.check_doc_naming` | Doc naming validation | stdout |  |
| SSOT-03 | `python -m scripts.checks.check_doc_registry` | Doc registry validation | stdout |  |
| SSOT-04 | `python -m scripts.checks.check_mermaid_label_len --root docs/ssot --max-len 18` | Mermaid label lint | stdout |  |
| SSOT-05 | `python -m scripts.checks.check_superseded_adr_refs` | Superseded ADR ref scan | stdout |  |
| SSOT-06 | `python -m scripts.checks.check_version_history` | Version history lint | stdout |  |
| SSOT-07 | `python -m scripts.checks.check_no_cjk` | CJK scan (SSOT) | stdout |  |
| SSOT-08 | `python scripts/lint/check_doc_links.py` | Doc link validation | stdout | Validates all markdown links and anchors (2700+ links). |
| SSOT-08A | `python scripts/checks/check_doc_size.py` | Doc size monitoring | stdout | Checks document size limits (500/750 line thresholds). |
| SSOT-08B | `python scripts/checks/check_doc_metrics.py` | Doc metrics dashboard | stdout + JSON | Generates comprehensive documentation metrics. |
| SSOT-08C | `python scripts/checks/check_doc_format.py` | Doc format validation | stdout | Validates heading structure, lists, and formatting. |
| SSOT-09 | `python -m scripts.sync.update_design_doc_counts --check` | Doc count check | stdout | Drop `--check` to update counts. |
| SSOT-10 | `python -m scripts.checks.check_cli_framework` | CLI framework lint | stdout | Ensures Typer-only CLIs. |
| SSOT-10A | `python -m scripts.checks.check_cli_smoke` | CLI smoke help check | stdout | Runs `--help` (and `--version` when available) across CLIs. |
| SSOT-10B | `python -m scripts.sync.sync_cli_inventory --check` | CLI inventory check | stdout | Drop `--check` to update the runbook inventory block. |
| SSOT-10C | `python -m di_effect_cli.doctor doctor plugins --check` | CLI plugin check | stdout | Fails if discovered plugins do not load or use reserved names. |
| SSOT-10D | `python -m scripts.checks.check_cli_completions` | CLI completions check | stdout | Runs completion generation in `--check` mode when outputs exist; generates when missing. |
| SSOT-10E | `python -m scripts.checks.check_cli_config` | CLI config wiring check | stdout | Ensures `--config`, `--config-section`, `--log-json`, and `apply_cli_options` usage. |
| SSOT-10F | `python -m scripts.checks.check_plugin_manifest_schema` | Plugin manifest schema gate | stdout | Validates schema format and core manifest validation rules. |
| SSOT-11 | `python -m scripts.checks.validate_policy_registry` | Policy registry lint | stdout |  |
| SSOT-12 | `python -m scripts.generate.export_policy_registry_json` | Export policy registry JSON | `packages/di-effect-data/src/di_effect_data/policy/registry.json` |  |
| SSOT-13 | `python -m scripts.checks.check_typevar_imports packages/di-effect-core/src/di_effect_core` | TypeVar import gate | stdout |  |
| SSOT-14 | `python -m scripts.checks.check_compat_imports` | Compat import gate | stdout |  |
| SSOT-28 | `python -m scripts.checks.check_compat_public_api` | Compat public export gate | stdout | Enforces direct exports in compat capability modules. |
| SSOT-29 | `python -m scripts.sync.sync_ide_settings --check --ide-dir .config/ide/pycharm` | IDE settings sync check | stdout | Ensures the tracked PyCharm template aligns with SSOT. |
| SSOT-15 | `python -m scripts.checks.check_tier_dependencies` | Tier dependency gate | stdout |  |
| SSOT-16 | `python -m scripts.checks.check_internal_imports` | Internal import gate | stdout |  |
| SSOT-17 | `python -m scripts.checks.check_bom` | BOM and LF line-ending check | stdout |  |
| SSOT-18 | `python -m scripts.checks.check_markdown_line_breaks` | Markdown line-break lint | stdout | Flags `<br>`, trailing `\`, and unseparated thematic breaks (`---`, `***`, `___`). |
| SSOT-19 | `python -m scripts.checks.check_markdown_format` | Markdown format lint | stdout |  |
| SSOT-20 | `python -m scripts.checks.check_legacy_artifact_paths` | Legacy artifact path lint | stdout |  |
| SSOT-21 | `python -m scripts.checks.check_pipeline_specs` | Pipeline spec validation | stdout | Strict policy rules. |
| SSOT-22 | `python -m scripts.checks.check_adr_metadata` | ADR metadata consistency | stdout | Aligns Updated/Latest Version with Version History. |
| SSOT-23 | `python -m scripts.checks.check_root_artifacts` | Root artifact guard | stdout | Fails if legacy root artifacts exist. |
| SSOT-24 | `python -m scripts.checks.check_tools_state` | Tools state guard | stdout | Fails if tool state exists under `tools/`. |
| SSOT-25 | `python -m scripts.checks.check_markdown_structure` | Markdown structure lint | stdout | Flags heading jumps and inconsistent table column counts; escape `\|` in table cells. |
| SSOT-26 | `python -m scripts.checks.check_ssot_metadata` | SSOT metadata lint | stdout | Requires metadata block after H1 with Status, Last Updated/Date, and Reference map. |
| SSOT-27 | `python -m scripts.checks.check_var_layout` | var layout lint | stdout | Fails if non-canonical entries exist under `var/`. |

---

## Tests

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-10 | `python -m scripts.run.run_tests` | Default unit + integration run | `var/reports/tests/` | Emits `summary.json` + `summary.md`; pass extra pytest args after `--pytest-args`; add `--evidence-tag <tag>` for `var/evidence/<tag>/run-tests.log`. |
| RUN-11 | `python -m scripts.run.run_tests --fast` | Fast iteration (no coverage, maxfail=1) | `var/reports/tests/` | Caps failures; disables coverage. |
| RUN-12 | `python -m scripts.run.run_changed_tests` | Diff-based selection | `var/reports/tests/` | Uses `DI_EFFECT_DIFF_BASE` or `origin/master`; add `--evidence-tag <tag>` for `changed-tests.log` + nested test evidence. |
| RUN-13 | `python -m scripts.run.run_matrix_tests` | Multi-Python matrix | `var/reports/tests/matrix/` | Auto-discovers user-level conda envs (under `~/.conda/envs`); honors `di-effect-core` `requires-python`; set `DI_EFFECT_MATRIX_SYSTEM_CONDA=1` to include system conda roots; use `--envlist py312,py313` to limit; add `--evidence-tag <tag>` for `matrix-tests.log` + summary. |
| RUN-13A | `python -m scripts.run.run_legacy_matrix` | Legacy (py36/py37) smoke matrix | `var/reports/tests/matrix/` | Defaults to `py36,py37` with fast/no-coverage settings; add `--envlist` to override and `--evidence-tag <tag>` for `legacy-matrix.log`. |
| RUN-14 | `python -m scripts.run.run_mutation_tests` | Mutation tests (opt-in) | stdout | Requires `mutmut`; add `--evidence-tag <tag>` for `var/evidence/<tag>/mutation-tests.log`. |
| RUN-15 | `python -m scripts.run.run_tests --allure --allure-single-file` | Tests + Allure report | `var/reports/tests/allure-report/` | Writes single-file `index.html`. |

---

## Docs + Publishing

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-16 | `python -m scripts.run.run_docs` | Build docs site | `var/artifacts/docs/html/` | Wraps Sphinx; install toolchain with `python -m pip install -e "packages/di-effect-core[docs]"`. |
| RUN-17 | `python -m scripts.run.run_docs --builder linkcheck --output-dir var/artifacts/docs/linkcheck` | Docs link check | `var/artifacts/docs/linkcheck/` | Writes `output.txt` under the output dir. |

---

## Code Quality (Local)

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-90 | `python -m scripts.run.run_mypy` | Type check (mypy) | stdout | Uses `pyproject.toml` config (Python 3.6 target); supports `DI_EFFECT_MYPY_PYTHON` override. |
| RUN-91 | `python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py` | Repo lint (ruff) | stdout | Requires Python 3.7+. |
| RUN-92 | `python -m ruff format --check packages scripts tests examples tools docs conftest.py sitecustomize.py` | Repo format check (ruff) | stdout | Requires Python 3.7+. Use `python -m ruff format ...` to auto-format. |
| RUN-94 | `python -m scripts.run.run_tests --pytest-args "--cov=packages/di-effect-core/src --cov-report=html"` | Core coverage report | `var/reports/tests/` | Produces `htmlcov/` under `var/reports/tests/`. |
| RUN-95 | `python -m scripts.checks.check_module_layout` | Module layout lint (docstring/import/__all__/ordering/dividers) | stdout | Best-effort scan for packages/tests/scripts/examples. RUN-01 uses changed-only by default; set `DI_EFFECT_MODULE_LAYOUT_FULL=1` to force full scans. |

---

## Examples + Scenarios

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-20 | `python -m scripts.run.run_examples` | Core example sweep | stdout | Uses repo `PYTHONPATH`; add `--verbose-output` to print it; add `--evidence-tag <tag>` for `var/evidence/<tag>/examples.log`. |
| RUN-21 | `python -m scripts.run.run_data_platform_examples` | Data platform PoCs | stdout + `var/` outputs | Add `--include-e2e` for quant daily flow; use `--evidence-tag <tag>` to snapshot logs in `var/evidence/<tag>/data-platform-examples.log` (JSON summary alongside). |
| RUN-21A | `python -m scripts.run.run_data_platform_golden_path --run-id <id>` | Data platform golden path (fundamental PIT) | `var/artifacts/golden_path/<id>/` | Use `--artifacts-dir` to override base; add `--clean` to reset run dir; add `--evidence-tag <tag>` for `var/evidence/<tag>/data-platform-golden-path.log`. |
| RUN-22 | `python -m scripts.run.run_wsgi_service --smoke-test` | WSGI example smoke | stdout | Uses `--port 0` by default; add `--evidence-tag <tag>` for `var/evidence/<tag>/wsgi-service.log`. |
| RUN-23 | `python -m scripts.run.run_wsgi_service` | Run WSGI example service | stdout | Use `--smoke-test` for smoke (RUN-22); add `--evidence-tag <tag>` for `var/evidence/<tag>/wsgi-service.log`. |
| RUN-80 | `python -m <module>` | Run a single module entrypoint | stdout | Use modules under `examples.core`, `examples.data_platform`, or a CLI module such as `pipeline_runner`. |

---

## Smoke + Diagnostics

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-24 | `python -m scripts.smoke.smoke_dataframe_io` | Dataframe IO smoke | stdout | Requires `DI_EFFECT_SMOKE_ENABLE=1`. |
| RUN-25 | `python -m scripts.smoke.smoke_connectors` | Connector smoke tests | stdout | Requires `DI_EFFECT_SMOKE_ENABLE=1`; needs integration env for real connectors. |
| RUN-34 | `python -m scripts.smoke.smoke_artifact_hygiene` | Artifact hygiene smoke | stdout | Fails if legacy root artifacts exist. |

---

## Ops + Tooling

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-26 | `python -m scripts.ops.airflow_ops pause --dag-id <dag_id>` | Airflow DAG operations | stdout | Actions: pause/unpause/trigger/clean; supports `--compose-file`, `--db-path`, `--db-url`, `--logs-dir`, `--logical-date`, `--conf`, `--replace`, `--wait`, `--wait-states`, `--wait-timeout`, `--wait-interval`, `--check-artifacts`, `--artifacts-dir`, `--artifacts-files`, `--artifacts-mode`; `clean` reads the container DB URL when non-sqlite, and adds `--dry-run`, `--states`, `--skip-runs`, `--skip-logs`. Use UTC or an explicit offset for `--logical-date` on non-UTC hosts to avoid `Logical date is in future`. |
| RUN-27 | `docker network create tools_default` | Create shared tools network | stdout | Ignore the error if the network already exists. |
| RUN-28 | `docker compose -f tools/airflow/docker-compose.airflow.yml up -d` | Bring up local Airflow stack | stdout | Use `down` to stop; requires Docker; start RUN-33 for Postgres (Airflow metadata) + MySQL (`mysql-bootstrap` creates `admin`/`app` users); if Postgres shows `pg_filenode.map` checksum errors, stop Airflow + Postgres, reset `var/tools/integration/postgres`, and rerun RUN-33 + RUN-28. |
| RUN-29 | `docker exec di-effect-airflow airflow dags <action> <dag_id>` | Airflow DAG CLI action | stdout | Actions: pause/unpause/trigger; use `airflow dags list --local` for unique DAG listing (serialized versions may show duplicates). |
| RUN-33 | `docker compose -f tools/<compose_file> up -d` | Bring up optional tool stack | stdout | Use `down` to stop; requires Docker. |
| RUN-35 | `python tools/data_map/scripts/run_local.py` | Generate data map overrides + snapshot | `var/tools/data_map/` | Uses `DI_EFFECT_DATA_MAP_*`; add `--serve` to start the API (requires `uvicorn`, see `tools/data_map/requirements.txt`). |
| RUN-36 | `python tools/data_map/scripts/run_local.py --serve --port 8000` | Run local data map API | `var/tools/data_map/` | Uses `var/tools/data_map/data_map.json` unless `--data-map-path` or `DI_EFFECT_DATA_MAP_PATH` is set. |
| RUN-37 | `python -m scripts.generate.generate_completions` | Generate shell completions for CLIs | `var/artifacts/completions/` | Use `--shell bash`/`--shell zsh` (repeatable) and `--check` for validation. |

---

## Benchmarks

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-30 | `python -B -m pytest tests/benchmarks/ --benchmark-json=var/benchmarks/latest.json --benchmark-only -v` | Canonical benchmark suite | `var/benchmarks/` | Writes `latest.json`. |
| RUN-30A | `python -m scripts.benchmarks.baseline save <name>` | Save a baseline snapshot | `var/benchmarks/.baseline/` | Updates `current.json` and `current.txt`. |
| RUN-31 | `python -B -m pytest tests/benchmarks/test_compilation.py::test_compilation_with_cache --benchmark-json=var/benchmarks/latest.json --benchmark-only -v` | Smoke benchmark | `var/benchmarks/` | Use for quick regression checks. |
| RUN-32 | `python -m scripts.benchmarks.compare --fail --threshold 0.20` | Compare benchmarks vs baseline | stdout | Defaults to `latest.json` and `.baseline/current.json`; use `--current` and `--baseline` to override. |

---

## Integration Stack

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-40 | `python -m scripts.run.run_integration_stack up` | Bring up integration stack | stdout | Actions: `up\|down\|ps\|logs`; add `--auto-down` to teardown after action; use `--profile heavy` for MSSQL/DolphinDB; set `MSSQL_IMAGE` to override the default SQL Server image (use a local mirror if MCR is blocked), `MSSQL_MEMORY_LIMIT_MB` to tune memory, and `MSSQL_DATA_DIR` to override the default named volume (host mounts on WSL/NTFS can crash SQL Server); add `--evidence-tag <tag>` for `var/evidence/<tag>/integration-stack.log`. |
| RUN-41 | `python -m scripts.run.run_integration_suite` | Stack + integration suite | `var/reports/tests/` | Runs tests against the stack; reads `.env.integration.local` when present (see `.env.integration.example`); set `DI_EFFECT_IT_REAL=1` for real connectors and `DI_EFFECT_IT_SKIP_MSSQL=1` if MSSQL is unavailable; add `--evidence-tag <tag>` for `integration-suite.log` + nested test evidence. |
| RUN-42 | `docker compose -f tools/integration/docker-compose.integration.yml up -d mysql && docker compose -f tools/integration/docker-compose.integration.yml run --rm mysql-bootstrap` | Recreate MySQL users | stdout | Use when Airflow/E2E reports `Access denied for user 'app'`; ensures `admin` + legacy users exist. Override `MYSQL_*` and `MYSQL_LEGACY_USERS` if you use custom credentials. |

---

## Maintenance

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-50 | `python -m scripts.maintenance.normalize_var_layout --apply` | Normalize `var/` layout | `var/` | Moves legacy paths into canonical tree; drop `--apply` for dry-run. |
| RUN-51 | `python -m scripts.maintenance.clean_artifacts --apply --include-var` | Remove legacy artifacts | stdout | Use `--include-tools` when cleaning tool state; also removes tool caches (for example, `tools/**/__pycache__`); drop `--apply` for dry-run. |
| RUN-52 | `python -m scripts.maintenance.normalize_tools_state --apply` | Normalize tool state | `var/tools/` | Moves tool runtime state from `tools/` into `var/tools/` (dry-run by default). |
| RUN-53 | `python -m scripts.maintenance.autonomous_evolve --profile daily` | Unattended auto-repair and evolution cycle | `var/evidence/<tag>/` | Profiles: daily, weekly, full; use `--evidence-tag <tag>` for evidence; add `--commit` to auto-commit changes; pass `--clean-artifacts` to prune legacy artifacts; writes `assumptions.json` when defaults are applied; add `--fail-on-revisit` to fail when unresolved assumptions exist. |
| RUN-54 | `python -m scripts.maintenance.summarize_assumptions --path var/evidence` | Summarize assumption logs | stdout | Use `--output var/artifacts/assumptions/summary.txt` to persist; add `--fail-on-revisit` to fail when `revisit=true` entries exist. |

Default flags:

- RUN-53: `--profile daily --evidence-tag auto_daily --fail-on-revisit`
- RUN-54: `--path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit`

Example (daily):

- `python -m scripts.maintenance.autonomous_evolve --profile daily --evidence-tag auto_daily --fail-on-revisit`
- `python -m scripts.maintenance.summarize_assumptions --path var/evidence --output var/artifacts/assumptions/summary.txt --fail-on-revisit`

---

## Dependency + Tooling Sync

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-61 | `python -m scripts.generate.generate_dev_requirements` | Regenerate dev requirements list | `requirements-dev.txt` | SSOT: `pyproject.toml` (`tool.di_effect.dev_requirements`). Add `--include-internal` to include internal packages. |
| RUN-62 | `python -m scripts.sync.sync_tooling_lists` | Sync tooling package lists | `pyproject.toml` | Add `--check` for verification only. |
| RUN-63 | `python -m scripts.generate.generate_optional_requirement_groups` | Regenerate optional requirement groups | `requirements-optional-pydantic1.txt`, `requirements-optional-pydantic2.txt` | SSOT: pyproject.toml (project.optional-dependencies). Add `--check` for verification only. |
| RUN-64 | `python -m scripts.generate.generate_policy_appendix` | Regenerate policy appendix | `docs/ssot/guides/data-platform/90_APPENDIX.md` | Local-only update from the in-repo policy registry. |
| RUN-65 | `python -m scripts.sync.sync_package_metadata_policy` | Sync package metadata extras tables | `docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md` | Add `--check` for verification only. |
| RUN-66 | `python -m scripts.sync.sync_package_metadata` | Sync package metadata fields | `packages/*/pyproject.toml` | Add `--check` for verification only. |
| RUN-67 | `python -m scripts.sync.sync_package_build_targets` | Sync package build targets | `packages/*/pyproject.toml` | Run after package/module renames; add `--check` for verification only. |
| RUN-68 | `python -m scripts.generate.generate_package_requirements` | Generate package requirements.txt files | `packages/*/requirements.txt` | SSOT: packages/*/pyproject.toml (project.dependencies). Add `--package <name>` to scope; add `--check` for verification only. |
| RUN-69 | `python -m scripts.generate.generate_pyproject_layout` | Generate canonical package pyproject layouts | `packages/*/pyproject.toml` | Add `--package <name>` to scope; add `--check` for verification only. |

---

## Makefile Shortcuts

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-70 | `make policy` | Makefile policy gate | stdout | Wraps RUN-01. |
| RUN-71 | `make test` | Makefile test suite | `var/reports/tests/` | Wraps RUN-10. |
| RUN-72 | `make lock` | Regenerate all lockfiles | `requirements-dev.lock`, `requirements-optional-pydantic1.lock`, `requirements-optional-pydantic2.lock` | Uses uv with a pinned Python version. |
| RUN-73 | `make lock-optional` | Generate optional lockfiles | `requirements-optional-pydantic1.lock`, `requirements-optional-pydantic2.lock` | Runs both pydantic splits. |
| RUN-74 | `make docs` | Build docs site | `var/artifacts/docs/html/` | Wraps RUN-16 (Sphinx). |
| RUN-75 | `make check` | Makefile policy + lint + tests | stdout | Wraps RUN-01 + RUN-90..92 + RUN-10. |
| RUN-76 | `make lint` | Makefile lint + format + type check | stdout | Ruff format/check + mypy (RUN-90..92). |
| RUN-77 | `make format` | Auto-format via Ruff | stdout | Use before lint. |
| RUN-78 | `make format-check` | Ruff format check | stdout | Equivalent to RUN-92. |
| RUN-79 | `make type-check` | Mypy type check | stdout | Equivalent to RUN-90. |
| RUN-81 | `make ide-check` | IDE settings sync check | stdout | Equivalent to SSOT-29. |
| RUN-82 | `make ide-sync` | Sync IDE settings | stdout | Updates the tracked template. |
| RUN-83 | `make ide-apply` | Apply IDE template locally | stdout | Preferred cross-platform: `python -m scripts.run.run_ide_apply` (wraps `sync_ide_settings.py`; supports `--ruff-mode`, `--ruff-path`, `--mypy-path`, `--run-on-save`, `--no-run-on-save`). |

---

## Packaging + CI

| ID | Command | Purpose | Outputs | Notes |
| --- | --- | --- | --- | --- |
| RUN-95 | `python -m pre_commit install --config .config/.pre-commit-config.yaml` | Install pre-commit hooks | `.git/hooks/` | Requires ENV-19. |
| RUN-96 | `python -m pre_commit run --config .config/.pre-commit-config.yaml --all-files` | Run pre-commit hooks | stdout | Use after updating tooling or configs. |
| RUN-97 | `hatch build` | Build a package artifact | `dist/` | Run inside a package directory. |
| RUN-98 | `tox` | Run tox matrix and quality gates | `var/cache/tox/` | Uses `tox.ini`; can be slow. |

---

## Environment Flags (Selected)

- `DI_EFFECT_DIFF_BASE`: base ref for `run_changed_tests.py`.
- `DI_EFFECT_PROPERTY_TESTS`: enable property tests (default off).
- `DI_EFFECT_LEGACY_TESTS`: enable legacy tests (default off).
- `DI_EFFECT_IT_REAL`: enable real connector integration (also gates E2E runs).
- `DI_EFFECT_IT_DUCKDB_PATH`: DuckDB path for integration tests.
- `DI_EFFECT_IT_DOLPHINDB_URL`: DolphinDB URL for E2E runs.
