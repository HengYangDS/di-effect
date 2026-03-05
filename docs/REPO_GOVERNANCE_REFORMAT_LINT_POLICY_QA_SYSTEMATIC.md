# 仓库治理全景文档（Reformat / Lint / Scripts / Policy / QA）

- 文档目标：用一份可执行、可追溯、可审计的全景文档说明本仓库质量治理体系。
- 文档范围：`reformat`、`lint`、`scripts`、`policy`、`qa` 及其文件与代码执行关系。
- 快照时间：2026-03-05（本地仓库状态）。

---

## 1. 治理架构总览

本仓库采用五层治理：策略配置中心 -> 运行时策略模块 -> 执行脚本 -> 本地钩子/CI 门禁 -> 报告产物。

1. 策略配置中心：以 `.config/tooling/repo/*.toml` 为单一来源（共 30 个 TOML）。
1. 运行时策略模块：`di_effect_tooling` 按领域加载策略（repo/artifacts/format/lint）。
1. 执行脚本：`scripts/run` 负责编排，`scripts/checks` 负责规则验证。
1. 门禁入口：`justfile`、`.githooks/*`、`.pre-commit-config.yaml`、GitHub/GitLab CI。
1. 产物与证据：统一输出到 `var/reports/*`、`var/artifacts/*`、`var/evidence/*`。

### 1.1 关键总控文件

- `justfile`
- `pyproject.toml`
- `tox.ini`
- `.pre-commit-config.yaml`
- `.editorconfig`
- `.gitattributes`
- `.gitignore`
- `.github/workflows/ci.yml`
- `.gitlab-ci.yml`
- `scripts/README.md`
- `docs/CI_CONTRACT.md`
- `docs/CI_EXECUTION_CHECKLIST.md`

### 1.2 统一映射矩阵（配置 -> 执行 -> 检查 -> 产物）

| 领域     | 配置来源                                                                        | 执行器                                                         | 检查器/门禁                                                        | 主要产物                                                        |
| -------- | ------------------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| Reformat | `.config/tooling/repo/format_selection.toml`、`.editorconfig`、`.gitattributes` | `just format`、`scripts/run/run_markdown_format.py`            | `check_format_selection.py`、pre-commit formatter hooks            | `var/reports/compliance/format-compliance.json`                 |
| Lint     | `.config/tooling/repo/lint_gates.toml`、`.config/lint/**`、`pyproject.toml`     | `just lint`、`scripts/run/run_policy.py`                       | ruff/mypy/ty/pydoclint/docstr-coverage + docs/config lint hooks    | `var/reports/compliance/*`、`var/reports/tests/*`               |
| Policy   | `.config/tooling/repo/*.toml`                                                   | `scripts/run/run_policy.py`、`scripts/run/run_ci_pipeline.py`  | `scripts/checks/*` + `.githooks/pre-commit` + `.githooks/pre-push` | `var/reports/compliance/*`、`var/evidence/*`                    |
| QA       | `pyproject.toml`、`tox.ini`、`.github/workflows/ci.yml`、`.gitlab-ci.yml`       | `scripts/run/run_tests.py`、`scripts/run/run_changed_tests.py` | coverage 阈值、tox 矩阵、CI jobs/stages                            | `var/reports/tests/junit.xml`、`var/reports/tests/coverage.xml` |

---

## 2. Reformat（格式化体系）

### 2.1 策略来源

- 格式选择总策略：`.config/tooling/repo/format_selection.toml`。
- 例外策略：`.config/tooling/repo/format_exceptions.toml`。
- 文档格式相关策略：`.config/tooling/repo/doc_format.toml`。
- 行尾与缩进基线：`.editorconfig` + `.gitattributes`。

### 2.2 执行器与检查器

- Python：`ruff format`（`pyproject.toml` + `just format/format-check`）。
- Markdown：`scripts/run/run_markdown_format.py` + `.config/lint/markdown/mdformat.toml`。
- 配置类文件：pre-commit hooks（`pretty-format-yaml/json/ini`、`taplo-format`、`yamllint`）。
- 选择策略校验：`scripts/checks/check_format_selection.py`。
- 合规报告：`scripts/run/run_compliance_report.py` 产出 JSON 报告。

### 2.3 代码关系链

1. `format_selection.toml` -> `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`。
1. `policy.py` 暴露 allowlist/disallow 规则 -> `check_format_selection.py`/`run_compliance_report.py` 消费。
1. 本地由 pre-commit hook + `just format-check` 执行，CI 中作为 policy 阶段的一部分执行。

---

## 3. Lint（静态与规范检查体系）

### 3.1 Lint 策略与配置层

- Lint gate 策略：`.config/tooling/repo/lint_gates.toml`。
- Python lint 配置：`.config/lint/python/*`。
- Markdown lint 配置：`.config/lint/markdown/*`。
- Prose lint 配置：`.config/lint/prose/*`。
- YAML/TOML lint 配置：`.config/lint/yaml/*`、`.config/lint/toml/*`。

### 3.2 Lint 执行面

- Python 质量：ruff / mypy / ty / pydoclint / docstr-coverage / import-linter / bandit / pip-audit。
- 文档质量：markdownlint / mdformat / codespell / vale / lychee / mermaid render。
- 配置与 schema：yamllint / taplo / check-jsonschema / spectral。
- pre-commit 总 hook 数：52（含本地 policy hooks）。

### 3.3 Mode 门控（由代码加载策略）

- import-linter modes: `local/full/scheduled`。
- bandit modes: `scheduled`。
- pip-audit modes: `scheduled`。
- changed-only 作用域由 `run_policy.py` 与 `lint/gate_policy.py` 协同决定。

---

## 4. Scripts（执行层架构）

### 4.1 脚本规模（排除 `__pycache__`）

- scripts 文件总数：220

| 子域          | 文件数 |
| ------------- | -----: |
| `__init__.py` |      1 |
| `_internal`   |      3 |
| `benchmarks`  |      2 |
| `checks`      |     73 |
| `docs`        |      2 |
| `env`         |      1 |
| `generate`    |      9 |
| `git`         |      3 |
| `lint`        |      1 |
| `maintenance` |     59 |
| `ops`         |      4 |
| `README.md`   |      1 |
| `run`         |     48 |
| `smoke`       |      3 |
| `sync`        |     10 |

### 4.2 执行角色分层

- `scripts/run/*`：任务编排入口（CI、policy、tests、docs、security、matrix）。
- `scripts/checks/*`：规则校验器（结构、边界、规范、策略一致性）。
- `scripts/sync/*`：模板与清单同步器（CI 模板、metadata、IDE 设置等）。
- `scripts/maintenance/*`：治理运维与自动化（清理、归一化、机会发现、闭环学习）。
- `scripts/generate/*`：派生产物生成器（policy registry、requirements、resource registry 等）。

### 4.3 关键编排器

- `scripts/run/run_policy.py`
- `scripts/run/run_ci_pipeline.py`
- `scripts/run/run_tests.py`
- `scripts/run/run_changed_tests.py`
- `scripts/run/run_compliance_report.py`

---

## 5. Policy（策略中心与运行时加载）

### 5.1 策略配置中心

- 目录：`.config/tooling/repo/`（共 30 个策略 TOML）。
- 特点：规则优先由 TOML + 运行时 loader 驱动。

### 5.2 运行时策略模块

- 运行时策略模块总数（含 loader）：26
- 主 loader：`packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py`。
- 执行边界策略：`.../repo/execution_boundary_policy.py`。
- Lint gate 策略：`.../lint/gate_policy.py`。
- Format 策略：`.../format/policy.py`。
- Artifact 策略：`.../artifacts/policy.py`。

### 5.3 Docker-first 执行边界（硬约束）

- `run_ci_pipeline.py` 中 `_enforce_docker_gate_policy` 强制本地 CI 在 Docker gate 内执行。
- `.githooks/pre-commit` 与 `.githooks/pre-push` 内置 docker gate 启动与容器内执行逻辑。
- `scripts/checks/check_execution_boundary.py` 校验 justfile/hook/ci pipeline 边界标记。
- Break-glass 变量：`DI_EFFECT_ALLOW_HOST_GATES=1`。

---

## 6. QA（测试、覆盖率、CI）

### 6.1 测试与覆盖率基线

- `pyproject.toml` 中 pytest 与 coverage 统一配置。
- coverage 阈值：`fail_under = 95`。
- 默认并行执行：`-n auto`（run_tests 支持覆盖阈值与 epsilon 容差控制）。

### 6.2 tox 兼容矩阵

- `tox.ini` envlist 覆盖：`py36..py313`，且包含 `lint` 与 `policy`。
- `skip_missing_interpreters = false`。

### 6.3 CI 分层

- GitHub：`policy -> precommit/docs/architecture/tests/...`，含 cross-platform、compat matrix、pydantic profiles、benchmarks。
- GitLab：对应 `policy/docs/test` stages，语义与本地/模板链路一致。
- CI 契约文档：`docs/CI_CONTRACT.md` + `docs/CI_EXECUTION_CHECKLIST.md`。

### 6.4 测试资产盘点

- 测试文件总数：366
- unit：350；integration：8；property：3；e2e：1；benchmarks：4
- `tests/unit/scripts`：88（脚本治理相关测试密度高）。
- policy 相关测试文件：30

---

## 7. 端到端执行链（文件 -> 代码 -> 门禁）

### 7.1 本地提交链（pre-commit）

1. 开发者改动文件。
1. `.githooks/pre-commit` 检查 docker gate，可自动拉起 `dev-gate`。
1. 在容器中执行 pre-commit hooks（格式化、lint、policy checks、文档检查）。
1. 失败即阻断提交；通过后允许提交。

### 7.2 推送链（pre-push）

1. `.githooks/pre-push` 启动/确认 docker gate。
1. 调用 `python -m scripts.run.run_ci_pipeline --mode fast|full`（容器内）。
1. 失败阻断 push。

### 7.3 统一编排链（just）

1. `just check` = `policy + lint + test`。
1. `just policy/lint/format/test/ci` 默认经 `docker-gate-up` + `docker-gate-exec`。
1. service 映射由执行边界策略控制（`dev-gate/ci-gate/docs-gate/security-gate`）。

### 7.4 CI 链（GitHub/GitLab）

1. Hosted CI job 触发。
1. `run_policy` 与 `run_tests` 进入对应 job。
1. 产物输出到 `var/reports/*` 与 `var/artifacts/*`，并上传为 CI artifacts。

---

## 8. 常用命令矩阵（本地 \<-> CI 对照）

| 目标         | 本地推荐命令                                  | 脚本入口                                            | CI 对应                                |
| ------------ | --------------------------------------------- | --------------------------------------------------- | -------------------------------------- |
| 全量 CI 门禁 | `just ci`                                     | `python -m scripts.run.run_ci_pipeline --mode full` | `policy/precommit/tests/docs/...` jobs |
| 快速门禁     | `just ci-fast`                                | `python -m scripts.run.run_ci_pipeline --mode fast` | fast 分支策略（changed-only）          |
| Policy       | `just policy`                                 | `python -m scripts.run.run_policy`                  | `policy` job/stage                     |
| Lint         | `just lint`                                   | 多个 `scripts/checks/*` + ruff/mypy/ty              | precommit/policy 子阶段                |
| Format 检查  | `just format-check`                           | ruff format + markdown/config formatter checks      | precommit/policy 子阶段                |
| 测试         | `just test`                                   | `python -m scripts.run.run_tests`                   | `tests*` jobs/stages                   |
| 变更测试     | `just test-changed`                           | `python -m scripts.run.run_changed_tests`           | fast/test-impact 路径                  |
| 合规模型报告 | `python -m scripts.run.run_compliance_report` | `run_compliance_report.py`                          | policy 子阶段                          |

### 8.1 全量步骤审计命令（避免遗漏）

- `python -m scripts.run.run_policy --list`：输出 policy gate 的完整执行清单（含 run/skip 与 mode 条件）。
- `python -m scripts.run.run_ci_pipeline --help`：输出 CI 编排参数与可跳过阶段。
- `python -m scripts.run.run_tests --help`：输出测试执行、覆盖率、报告、证据参数。
- `python -m scripts.run.run_changed_tests --help`：输出 diff 选测与 fallback 规则。

---

## 9. 完整性声明（本快照）

- policy TOML：30 个（附录 A）。
- lint 配置：19 个（附录 B）。
- CI 配置模板：11 个（附录 C）。
- githooks：6 个（附录 D）。
- pre-commit hooks：52 个（附录 E）。
- scripts：220 个文件（附录 F）。
- package：31 个（附录 G）。
- policy 测试：30 个（附录 H）。

---

## 附录 A：`.config/tooling/repo` 全量文件（30）

- `.config/tooling/repo/artifacts.toml`
- `.config/tooling/repo/cli_framework.toml`
- `.config/tooling/repo/commit_message.toml`
- `.config/tooling/repo/compat_imports.toml`
- `.config/tooling/repo/config_layout.toml`
- `.config/tooling/repo/diff_coverage.toml`
- `.config/tooling/repo/doc_format.toml`
- `.config/tooling/repo/doc_freshness.toml`
- `.config/tooling/repo/doc_metrics.toml`
- `.config/tooling/repo/doc_naming.toml`
- `.config/tooling/repo/doc_registry.toml`
- `.config/tooling/repo/doc_size.toml`
- `.config/tooling/repo/doc_uniqueness.toml`
- `.config/tooling/repo/execution_boundary.toml`
- `.config/tooling/repo/format_exceptions.toml`
- `.config/tooling/repo/format_selection.toml`
- `.config/tooling/repo/layout.toml`
- `.config/tooling/repo/lint_gates.toml`
- `.config/tooling/repo/noncanonical_artifact_paths.toml`
- `.config/tooling/repo/optional_dependencies.toml`
- `.config/tooling/repo/owners.toml`
- `.config/tooling/repo/package_build_targets.toml`
- `.config/tooling/repo/package_data_layout.toml`
- `.config/tooling/repo/pipeline_specs.toml`
- `.config/tooling/repo/resource_rules.toml`
- `.config/tooling/repo/root_artifacts.toml`
- `.config/tooling/repo/script_literals.toml`
- `.config/tooling/repo/section_governance.toml`
- `.config/tooling/repo/section_governance_exceptions.toml`
- `.config/tooling/repo/spec_deltas.toml`

---

## 附录 B：`.config/lint` 全量文件（19）

- `.config/lint/markdown/.markdownlint-cli2.yaml`
- `.config/lint/markdown/mdformat.toml`
- `.config/lint/markdown/mermaid.json`
- `.config/lint/markdown/README.md`
- `.config/lint/prose/codespell.ini`
- `.config/lint/prose/README.md`
- `.config/lint/prose/vale.ini`
- `.config/lint/python/bandit.toml`
- `.config/lint/python/docstr-coverage.yaml`
- `.config/lint/python/docstr-coverage-strict.yaml`
- `.config/lint/python/import-linter.ini`
- `.config/lint/python/README.md`
- `.config/lint/README.md`
- `.config/lint/toml/format-style.toml`
- `.config/lint/toml/README.md`
- `.config/lint/toml/taplo.toml`
- `.config/lint/yaml/README.md`
- `.config/lint/yaml/spectral.yaml`
- `.config/lint/yaml/yamllint.yaml`

---

## 附录 C：`.config/ci` 全量文件（11）

- `.config/ci/act.local.matrix.yml`
- `.config/ci/act.local.yml`
- `.config/ci/cross-platform-compat.toml`
- `.config/ci/github-actions.yml.template`
- `.config/ci/gitlab-ci.local.matrix.yml`
- `.config/ci/gitlab-ci.local.yml`
- `.config/ci/gitlab-ci.yml.template`
- `.config/ci/justfile-ci.py.template`
- `.config/ci/README.md`
- `.config/ci/renovate.json.template`
- `.config/ci/test-impact-map.toml`

---

## 附录 D：`.githooks` 全量文件（6）

- `.githooks/_cleanup_branches.py`
- `.githooks/commit-msg`
- `.githooks/post-merge`
- `.githooks/post-rewrite`
- `.githooks/pre-commit`
- `.githooks/pre-push`

---

## 附录 E：pre-commit Hook IDs（52）

- `check-added-large-files`
- `fix-byte-order-marker`
- `check-merge-conflict`
- `check-toml`
- `check-yaml`
- `check-json`
- `pretty-format-json`
- `end-of-file-fixer`
- `mixed-line-ending`
- `trailing-whitespace`
- `shfmt`
- `shellcheck`
- `pretty-format-yaml`
- `pretty-format-ini`
- `pretty-format-ini`
- `yamllint`
- `taplo-format`
- `taplo-lint`
- `ruff`
- `ruff-format`
- `nbstripout`
- `check-jsonschema`
- `gitleaks`
- `format-section-governance`
- `check-section-governance`
- `check-execution-boundary`
- `check-ini-syntax`
- `spectral`
- `docformatter`
- `pydoclint`
- `mypy`
- `ty`
- `check-module-layout`
- `check-package-data-layout`
- `check-visibility-paths`
- `check-config-layout`
- `check-spec-deltas`
- `check-script-literals`
- `check-cross-platform-compat`
- `check-ci-template-consistency`
- `check-format-selection`
- `run-compliance-report`
- `ide-settings-check`
- `run-package-metadata-policy`
- `check-typevar-imports`
- `check-adr-code-links`
- `normalize-markdown-eof`
- `normalize-markdown-thematic-breaks`
- `codespell`
- `vale`
- `doc-checks-fast`
- `check-doc-metrics`

---

## 附录 F：`scripts` 全量文件（排除 `__pycache__`，共 220）

- `scripts/__init__.py`
- `scripts/_internal/__init__.py`
- `scripts/_internal/doc_checks.py`
- `scripts/_internal/opportunity_engine.py`
- `scripts/benchmarks/baseline.py`
- `scripts/benchmarks/compare.py`
- `scripts/checks/check_adr_code_links.py`
- `scripts/checks/check_adr_metadata.py`
- `scripts/checks/check_bom.py`
- `scripts/checks/check_ci_template_consistency.py`
- `scripts/checks/check_cli_completions.py`
- `scripts/checks/check_cli_config.py`
- `scripts/checks/check_cli_framework.py`
- `scripts/checks/check_cli_smoke.py`
- `scripts/checks/check_commit_messages.py`
- `scripts/checks/check_compat_imports.py`
- `scripts/checks/check_compat_public_api.py`
- `scripts/checks/check_config_layout.py`
- `scripts/checks/check_cross_platform_compat.py`
- `scripts/checks/check_dependency_consistency.py`
- `scripts/checks/check_dependency_floor.py`
- `scripts/checks/check_diff_coverage.py`
- `scripts/checks/check_doc_anchors.py`
- `scripts/checks/check_doc_contracts.py`
- `scripts/checks/check_doc_format.py`
- `scripts/checks/check_doc_freshness.py`
- `scripts/checks/check_doc_metrics.py`
- `scripts/checks/check_doc_modules.py`
- `scripts/checks/check_doc_naming.py`
- `scripts/checks/check_doc_native_markdown.py`
- `scripts/checks/check_doc_registry.py`
- `scripts/checks/check_doc_size.py`
- `scripts/checks/check_doc_uniqueness.py`
- `scripts/checks/check_execution_boundary.py`
- `scripts/checks/check_format_selection.py`
- `scripts/checks/check_format_template_schema.py`
- `scripts/checks/check_guidelines_links.py`
- `scripts/checks/check_ini_syntax.py`
- `scripts/checks/check_internal_imports.py`
- `scripts/checks/check_lock_platform_markers.py`
- `scripts/checks/check_markdown_format.py`
- `scripts/checks/check_markdown_line_breaks.py`
- `scripts/checks/check_markdown_lint.py`
- `scripts/checks/check_markdown_structure.py`
- `scripts/checks/check_mcp_render_contract.py`
- `scripts/checks/check_mermaid_label_len.py`
- `scripts/checks/check_mermaid_render.py`
- `scripts/checks/check_module_layout.py`
- `scripts/checks/check_no_cjk.py`
- `scripts/checks/check_no_shims_or_deprecated.py`
- `scripts/checks/check_noncanonical_artifact_paths.py`
- `scripts/checks/check_optional_dependencies.py`
- `scripts/checks/check_optional_extras.py`
- `scripts/checks/check_package_build_targets.py`
- `scripts/checks/check_package_data_layout.py`
- `scripts/checks/check_package_metadata.py`
- `scripts/checks/check_pipeline_specs.py`
- `scripts/checks/check_plugin_manifest_schema.py`
- `scripts/checks/check_py36_compat.py`
- `scripts/checks/check_pyproject_layout.py`
- `scripts/checks/check_require_callable.py`
- `scripts/checks/check_resource_schema.py`
- `scripts/checks/check_resource_script_locations.py`
- `scripts/checks/check_resource_uris.py`
- `scripts/checks/check_root_artifacts.py`
- `scripts/checks/check_script_literals.py`
- `scripts/checks/check_section_governance.py`
- `scripts/checks/check_section_headers.py`
- `scripts/checks/check_spec_deltas.py`
- `scripts/checks/check_ssot_metadata.py`
- `scripts/checks/check_superseded_adr_refs.py`
- `scripts/checks/check_test_layout.py`
- `scripts/checks/check_tier_dependencies.py`
- `scripts/checks/check_tools_state.py`
- `scripts/checks/check_typevar_imports.py`
- `scripts/checks/check_var_layout.py`
- `scripts/checks/check_version_history.py`
- `scripts/checks/check_visibility_paths.py`
- `scripts/checks/validate_policy_registry.py`
- `scripts/docs/generate_ssot_views.py`
- `scripts/docs/new_doc.py`
- `scripts/env/bootstrap_env.py`
- `scripts/generate/export_policy_registry_json.py`
- `scripts/generate/generate_completions.py`
- `scripts/generate/generate_dev_requirements.py`
- `scripts/generate/generate_optional_requirement_groups.py`
- `scripts/generate/generate_package_requirements.py`
- `scripts/generate/generate_policy_appendix.py`
- `scripts/generate/generate_pyproject_layout.py`
- `scripts/generate/generate_resource_registry.py`
- `scripts/generate/resource_tool.py`
- `scripts/git/__init__.py`
- `scripts/git/fast_forward_master.py`
- `scripts/git/setup.py`
- `scripts/lint/check_doc_links.py`
- `scripts/maintenance/_refactor_ssot_signals.py`
- `scripts/maintenance/_refactor_structural_signals.py`
- `scripts/maintenance/add_doc_dates.py`
- `scripts/maintenance/audit_process_lifecycle.py`
- `scripts/maintenance/auto_optimize_docs.py`
- `scripts/maintenance/autonomous_evolve.py`
- `scripts/maintenance/autonomy_service_registry.py`
- `scripts/maintenance/build_repo_graph_index.py`
- `scripts/maintenance/classify_doc_changes.py`
- `scripts/maintenance/clean_artifacts.py`
- `scripts/maintenance/cleanup_legacy_host_runtime.py`
- `scripts/maintenance/diff_compliance_report.py`
- `scripts/maintenance/discover_refactor_opportunities.py`
- `scripts/maintenance/discover_skill_opportunities.py`
- `scripts/maintenance/fix_doc_format.py`
- `scripts/maintenance/format_migration_audit.py`
- `scripts/maintenance/generate_abstraction_recommendations.py`
- `scripts/maintenance/generate_docs_toctree.py`
- `scripts/maintenance/generate_guidelines_bundle.py`
- `scripts/maintenance/harden_collaboration.py`
- `scripts/maintenance/heal_mcp_memory_root_pollution.py`
- `scripts/maintenance/ingest_external_knowledge.py`
- `scripts/maintenance/install_local_scheduler_startup.py`
- `scripts/maintenance/maintain_autonomy_memory.py`
- `scripts/maintenance/manage_autonomy_runtime.py`
- `scripts/maintenance/manage_autonomy_service.py`
- `scripts/maintenance/manage_local_scheduler.py`
- `scripts/maintenance/normalize_line_endings.py`
- `scripts/maintenance/normalize_markdown_compact_metrics.py`
- `scripts/maintenance/normalize_markdown_eof.py`
- `scripts/maintenance/normalize_markdown_reference_breaks.py`
- `scripts/maintenance/normalize_markdown_thematic_breaks.py`
- `scripts/maintenance/normalize_mermaid_inline_renderer.py`
- `scripts/maintenance/normalize_mermaid_long_labels.py`
- `scripts/maintenance/normalize_mermaid_spacing.py`
- `scripts/maintenance/normalize_module_layout.py`
- `scripts/maintenance/normalize_tools_state.py`
- `scripts/maintenance/normalize_var_layout.py`
- `scripts/maintenance/process_lifecycle.py`
- `scripts/maintenance/rebalance_docs.py`
- `scripts/maintenance/record_quality_trends.py`
- `scripts/maintenance/run_autonomous_if_dirty.py`
- `scripts/maintenance/run_destructive_refactor_lane.py`
- `scripts/maintenance/run_diff_validation.py`
- `scripts/maintenance/run_local_scheduler.py`
- `scripts/maintenance/run_p0_p13_rollout.py`
- `scripts/maintenance/run_p0_p6_rollout.py`
- `scripts/maintenance/run_single_agent_orchestrator.py`
- `scripts/maintenance/scaffold_creative_mode.py`
- `scripts/maintenance/scaffold_format_templates.py`
- `scripts/maintenance/scan_placeholders.py`
- `scripts/maintenance/schedule_autonomous_evolve.py`
- `scripts/maintenance/style_opportunity_autopilot.py`
- `scripts/maintenance/summarize_assumptions.py`
- `scripts/maintenance/sync_refactor_opportunity_tasks.py`
- `scripts/maintenance/sync_skill_evolution_tasks.py`
- `scripts/maintenance/tune_skill_opportunity_weights.py`
- `scripts/maintenance/tune_skill_sync_policy.py`
- `scripts/maintenance/update_doc_auto_blocks.py`
- `scripts/ops/_airflow_cleanup_container.py`
- `scripts/ops/airflow_ops.py`
- `scripts/ops/cleanup_mcp_memory_processes.py`
- `scripts/ops/mcp_dev_check.py`
- `scripts/README.md`
- `scripts/run/run_act.py`
- `scripts/run/run_agentic_mermaid_ci_gate.py`
- `scripts/run/run_agentic_mermaid_pipeline.py`
- `scripts/run/run_agentic_workflow.py`
- `scripts/run/run_architecture_graphs.py`
- `scripts/run/run_bandit.py`
- `scripts/run/run_benchmarks.py`
- `scripts/run/run_changed_tests.py`
- `scripts/run/run_ci_emulators.py`
- `scripts/run/run_ci_pipeline.py`
- `scripts/run/run_compliance_report.py`
- `scripts/run/run_daily_snapshots.py`
- `scripts/run/run_data_platform_examples.py`
- `scripts/run/run_data_platform_golden_path.py`
- `scripts/run/run_diagram_design_workflow.py`
- `scripts/run/run_doc_checks.py`
- `scripts/run/run_doc_checks_fast.py`
- `scripts/run/run_docformatter.py`
- `scripts/run/run_docos_rollout.py`
- `scripts/run/run_docs.py`
- `scripts/run/run_docstr_coverage.py`
- `scripts/run/run_examples.py`
- `scripts/run/run_gitlab_ci_local.py`
- `scripts/run/run_gitleaks_local.py`
- `scripts/run/run_grimp.py`
- `scripts/run/run_ide_apply.py`
- `scripts/run/run_import_linter.py`
- `scripts/run/run_integration_stack.py`
- `scripts/run/run_integration_suite.py`
- `scripts/run/run_markdown_format.py`
- `scripts/run/run_matrix_tests.py`
- `scripts/run/run_mcp_inspector.py`
- `scripts/run/run_mermaid_layout_compare.py`
- `scripts/run/run_mermaid_render.py`
- `scripts/run/run_mutation_tests.py`
- `scripts/run/run_mypy.py`
- `scripts/run/run_pip_audit.py`
- `scripts/run/run_policy.py`
- `scripts/run/run_public_api_inventory.py`
- `scripts/run/run_pyan.py`
- `scripts/run/run_pydeps.py`
- `scripts/run/run_pydoclint.py`
- `scripts/run/run_pyreverse.py`
- `scripts/run/run_tests.py`
- `scripts/run/run_tox_docker_matrix.py`
- `scripts/run/run_ty.py`
- `scripts/run/run_vale.py`
- `scripts/run/run_wsgi_service.py`
- `scripts/smoke/smoke_artifact_hygiene.py`
- `scripts/smoke/smoke_connectors.py`
- `scripts/smoke/smoke_dataframe_io.py`
- `scripts/sync/sync_ci_templates.py`
- `scripts/sync/sync_cli_inventory.py`
- `scripts/sync/sync_format_selection_guide.py`
- `scripts/sync/sync_ide_settings.py`
- `scripts/sync/sync_mcp_examples.py`
- `scripts/sync/sync_package_build_targets.py`
- `scripts/sync/sync_package_metadata.py`
- `scripts/sync/sync_package_metadata_policy.py`
- `scripts/sync/sync_tooling_lists.py`
- `scripts/sync/update_design_doc_counts.py`

---

## 附录 G：`packages` 全量模块（31）

- `packages/di-effect-ai`
- `packages/di-effect-api`
- `packages/di-effect-async`
- `packages/di-effect-cli`
- `packages/di-effect-cloud`
- `packages/di-effect-collections`
- `packages/di-effect-compat`
- `packages/di-effect-core`
- `packages/di-effect-data`
- `packages/di-effect-dataeng`
- `packages/di-effect-dataframe`
- `packages/di-effect-db`
- `packages/di-effect-distributed`
- `packages/di-effect-events`
- `packages/di-effect-fp`
- `packages/di-effect-governance`
- `packages/di-effect-observability`
- `packages/di-effect-orchestration`
- `packages/di-effect-perf`
- `packages/di-effect-reactive`
- `packages/di-effect-saga`
- `packages/di-effect-security`
- `packages/di-effect-serialization`
- `packages/di-effect-stdlib`
- `packages/di-effect-stream`
- `packages/di-effect-system`
- `packages/di-effect-test`
- `packages/di-effect-text`
- `packages/di-effect-tooling`
- `packages/di-effect-validators`
- `packages/di-effect-web`

---

## 附录 H：Policy 相关测试文件（30）

- `tests/unit/di_effect_cli/test_run_policy.py`
- `tests/unit/di_effect_core/test_policy.py`
- `tests/unit/di_effect_data/test_policy_resolution.py`
- `tests/unit/di_effect_perf/test_caching_policy.py`
- `tests/unit/di_effect_tooling/test_artifacts_policy.py`
- `tests/unit/di_effect_tooling/test_cli_framework_policy.py`
- `tests/unit/di_effect_tooling/test_commit_message_policy.py`
- `tests/unit/di_effect_tooling/test_compat_imports_policy.py`
- `tests/unit/di_effect_tooling/test_config_layout_policy.py`
- `tests/unit/di_effect_tooling/test_diff_coverage_policy.py`
- `tests/unit/di_effect_tooling/test_doc_format_policy.py`
- `tests/unit/di_effect_tooling/test_doc_freshness_policy.py`
- `tests/unit/di_effect_tooling/test_doc_metrics_policy.py`
- `tests/unit/di_effect_tooling/test_doc_naming_policy.py`
- `tests/unit/di_effect_tooling/test_doc_registry_policy.py`
- `tests/unit/di_effect_tooling/test_doc_size_policy.py`
- `tests/unit/di_effect_tooling/test_doc_uniqueness_policy.py`
- `tests/unit/di_effect_tooling/test_execution_boundary_policy.py`
- `tests/unit/di_effect_tooling/test_lint_gate_policy.py`
- `tests/unit/di_effect_tooling/test_noncanonical_artifact_paths_policy.py`
- `tests/unit/di_effect_tooling/test_optional_dependencies_policy.py`
- `tests/unit/di_effect_tooling/test_package_build_targets_policy.py`
- `tests/unit/di_effect_tooling/test_package_data_layout_policy.py`
- `tests/unit/di_effect_tooling/test_pipeline_specs_policy.py`
- `tests/unit/di_effect_tooling/test_policy_loader.py`
- `tests/unit/di_effect_tooling/test_resource_rules_policy.py`
- `tests/unit/di_effect_tooling/test_root_artifacts_policy.py`
- `tests/unit/di_effect_tooling/test_script_literals_policy.py`
- `tests/unit/di_effect_tooling/test_spec_deltas_policy.py`
- `tests/unit/scripts/test_tune_skill_sync_policy.py`

---

## 附录 I：运行时策略模块清单（含 loader，共 26）

- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_framework_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/commit_message_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_size_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/noncanonical_artifact_paths_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_literals_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy_loader.py`

---

## 附录 J：Runbook 清单（10）

- `docs/ssot/guides/reference/runbooks/01_ENVIRONMENT_SETUP.md`
- `docs/ssot/guides/reference/runbooks/02_POLICY_GATES.md`
- `docs/ssot/guides/reference/runbooks/03_TESTS_AND_DOCS.md`
- `docs/ssot/guides/reference/runbooks/04_ANALYSIS_AND_ARCH.md`
- `docs/ssot/guides/reference/runbooks/05_SCENARIOS_AND_IR.md`
- `docs/ssot/guides/reference/runbooks/06_OPS_AND_DIAGNOSTICS.md`
- `docs/ssot/guides/reference/runbooks/07_BENCHMARKS.md`
- `docs/ssot/guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md`
- `docs/ssot/guides/reference/runbooks/09_JUSTFILE_AND_CI.md`
- `docs/ssot/guides/reference/runbooks/README.md`

---

## 附录 K：Rules 清单（30）

- `rules/agents/AGENTS.md`
- `rules/agents/AUTONOMY.md`
- `rules/agents/COORDINATION.md`
- `rules/guidelines.md`
- `rules/guidelines/advanced_topics.md`
- `rules/guidelines/appendices/artifact_paths.md`
- `rules/guidelines/appendices/compatibility_matrix.md`
- `rules/guidelines/appendices/full_decision_matrix_reference.md`
- `rules/guidelines/appendices/glossary.md`
- `rules/guidelines/appendices/operational_flags_and_commands.md`
- `rules/guidelines/appendices/project_example_snippets.md`
- `rules/guidelines/appendices/README.md`
- `rules/guidelines/appendices/ssot_reference_map.md`
- `rules/guidelines/context_rationale.md`
- `rules/guidelines/decision_lookup.md`
- `rules/guidelines/implementation_reference.md`
- `rules/guidelines/metadata.md`
- `rules/guidelines/quality_assurance.md`
- `rules/guidelines/quick_reference.md`
- `rules/guidelines/README.md`
- `rules/guidelines/scope_boundary.md`
- `rules/lint/baselines/pydoclint-baseline.json`
- `rules/lint/baselines/vale-baseline.json`
- `rules/lint/module_layout.schema.json`
- `rules/lint/README.md`
- `rules/lint/vale/styles/project/Terms.yml`
- `rules/lint/vale/styles/project/Weasel.yml`
- `rules/lint/vale/styles/project_strict/RelativeTime.yml`
- `rules/lint/vale/styles/project_strict/VagueExecution.yml`
- `rules/README.md`
