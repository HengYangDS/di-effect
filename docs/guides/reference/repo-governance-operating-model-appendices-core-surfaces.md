# Repository Governance Operating Model: Completeness Appendices (Part 1)

- **Status**: Active
- **Last Updated**: 2026-04-23
- **Reference map**: [Reference Guides Index](README.md)

Back: [Completeness Appendices Index](repo-governance-operating-model-appendices.md)

## Scope

Part 1 includes appendices A-G (config, lint, CI, hooks, pre-commit ids, scripts, packages).

### Appendix A: Policy Config Files (33 repo policy manifests)

- [`.config/tooling/repo/artifacts.toml`](../../../.config/tooling/repo/artifacts.toml)
- [`.config/tooling/repo/cli_framework.toml`][ref-1]
- [`.config/tooling/repo/commit_message.toml`][ref-2]
- [`.config/tooling/repo/python_portability_authority.toml`][ref-3]
- [`.config/tooling/repo/config_layout.toml`][ref-4]
- [`.config/tooling/repo/diff_coverage.toml`][ref-5]
- [`.config/tooling/repo/doc_anchors.toml`][ref-6]
- [`.config/tooling/repo/doc_format.toml`][ref-7]
- [`.config/tooling/repo/doc_freshness.toml`][ref-8]
- [`.config/tooling/repo/doc_metrics.toml`][ref-9]
- [`.config/tooling/repo/doc_naming.toml`][ref-10]
- [`.config/tooling/repo/doc_native_markdown.toml`][ref-11]
- [`.config/tooling/repo/doc_registry.toml`][ref-12]
- [`.config/tooling/repo/doc_size.toml`](../../../.config/tooling/repo/doc_size.toml)
- [`.config/tooling/repo/doc_uniqueness.toml`][ref-13]
- [`.config/tooling/repo/execution_boundary.toml`][ref-14]
- [`.config/tooling/repo/format_selection.toml`][ref-15]
- [`.config/tooling/repo/governance_reporting.toml`][ref-16]
- [`.config/tooling/repo/layout.toml`](../../../.config/tooling/repo/layout.toml)
- [`.config/tooling/repo/lint_gates.toml`][ref-17]
- [`.config/tooling/repo/noncanonical_artifact_paths.toml`][ref-18]
- [`.config/tooling/repo/optional_dependencies.toml`][ref-19]
- [`.config/tooling/repo/owners.toml`](../../../.config/tooling/repo/owners.toml)
- [`.config/tooling/repo/package_build_targets.toml`][ref-20]
- [`.config/tooling/repo/package_data_layout.toml`][ref-21]
- [`.config/tooling/repo/package_metadata.toml`][ref-22]
- [`.config/tooling/repo/pipeline_specs.toml`][ref-23]
- [`.config/tooling/repo/py36_compat.toml`][ref-24]
- [`.config/tooling/repo/resource_rules.toml`][ref-25]
- [`.config/tooling/repo/root_artifacts.toml`][ref-26]
- [`.config/tooling/repo/command_literals.toml`][ref-27]
- [`.config/tooling/repo/section_governance.toml`][ref-28]
- [`.config/tooling/repo/spec_deltas.toml`][ref-29]

### Appendix B: Lint Config Files ([`.config/lint/README.md`](../../../.config/lint/README.md), 19)

- [`.config/lint/markdown/.markdownlint-cli2.yaml`][ref-30]
- [`.config/lint/markdown/mdformat.toml`](../../../.config/lint/markdown/mdformat.toml)
- [`.config/lint/markdown/mermaid.json`](../../../.config/lint/markdown/mermaid.json)
- [`.config/lint/markdown/README.md`](../../../.config/lint/markdown/README.md)
- [`.config/lint/prose/codespell.ini`](../../../.config/lint/prose/codespell.ini)
- [`.config/lint/prose/README.md`](../../../.config/lint/prose/README.md)
- [`.config/lint/prose/vale.ini`](../../../.config/lint/prose/vale.ini)
- [`.config/lint/python/bandit.toml`](../../../.config/lint/python/bandit.toml)
- [`.config/lint/python/docstr-coverage-strict.yaml`][ref-31]
- [`.config/lint/python/docstr-coverage.yaml`][ref-32]
- [`.config/lint/python/import-linter.ini`][ref-33]
- [`.config/lint/python/README.md`](../../../.config/lint/python/README.md)
- [`.config/lint/README.md`](../../../.config/lint/README.md)
- [`.config/lint/toml/format-style.toml`](../../../.config/lint/toml/format-style.toml)
- [`.config/lint/toml/README.md`](../../../.config/lint/toml/README.md)
- [`.config/lint/toml/taplo.toml`](../../../.config/lint/toml/taplo.toml)
- [`.config/lint/yaml/README.md`](../../../.config/lint/yaml/README.md)
- [`.config/lint/yaml/spectral.yaml`](../../../.config/lint/yaml/spectral.yaml)
- [`.config/lint/yaml/yamllint.yaml`](../../../.config/lint/yaml/yamllint.yaml)

### Appendix C: CI Config and Templates ([`.config/ci/README.md`](../../../.config/ci/README.md), 10)

- [`.config/ci/act.local.matrix.yml`](../../../.config/ci/act.local.matrix.yml)
- [`.config/ci/act.local.yml`](../../../.config/ci/act.local.yml)
- [`.config/ci/cross-platform-portability.toml`][ref-34]
- [`.config/ci/github-actions.yml.template`][ref-35]
- [`.config/ci/gitlab-ci.local.matrix.yml`][ref-36]
- [`.config/ci/gitlab-ci.local.yml`](../../../.config/ci/gitlab-ci.local.yml)
- [`.config/ci/gitlab-ci.yml.template`](../../../.config/ci/gitlab-ci.yml.template)
- [`.config/ci/justfile-ci.py.template`](../../../.config/ci/justfile-ci.py.template)
- [`.config/ci/README.md`](../../../.config/ci/README.md)
- [`.config/ci/renovate.json.template`](../../../.config/ci/renovate.json.template)

### Appendix D: Git Hook Files (`.githooks`, 7)

- [`.githooks/commit-msg`](../../../.githooks/commit-msg)
- [`.githooks/post-checkout`](../../../.githooks/post-checkout)
- [`.githooks/post-merge`](../../../.githooks/post-merge)
- [`.githooks/post-rewrite`](../../../.githooks/post-rewrite)
- [`.githooks/pre-commit`](../../../.githooks/pre-commit)
- [`.githooks/pre-push`](../../../.githooks/pre-push)
- [`.githooks/prepare-commit-msg`](../../../.githooks/prepare-commit-msg)

### Appendix E: Pre-commit Hook IDs (52)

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
- `check-cli-config`
- `spectral`
- `docformatter`
- `pydoclint`
- `mypy`
- `ty`
- `check-module-layout`
- `check-package-data-layout`
- `check-visibility-paths`
- `check-spec-deltas`
- `check-command-literals`
- `check-cross-platform-portability`
- `check-format-selection`
- `run-compliance-report`
- `ide-settings-check`
- `run-package-metadata-policy`
- `check-typevar-imports`
- `normalize-markdown-eof`
- `normalize-markdown-thematic-breaks`
- `codespell`
- `vale`
- `doc-checks-fast`
- `check-doc-metrics`

### Appendix F: Script Inventory (command-plane entries, excluding `__pycache__`, 340)

| Domain        | File Count |
| ------------- | ---------: |
| `README.md`   |          1 |
| `__init__.py` |          1 |
| `benchmarks`  |          2 |
| `checks`      |        131 |
| `docs`        |         12 |
| `env`         |          3 |
| `lint`        |          0 |
| `maintenance` |        178 |
| `ops`         |          9 |
| `smoke`       |          3 |

Full script file list:

- [`packages/di-effect-tooling/src/di_effect_tooling/docs/checks/planning.py`][ref-37]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  ([source][ref-38])
- `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py`
  ([source][ref-39])
- `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py`
  ([source][ref-40])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/adr_code_links.py`
  ([source][ref-41])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/adr_metadata.py` ([source][ref-42])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality` `bom.py`
  ([source][ref-43])
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py`][ref-44]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli` `completions.py`
  ([source][ref-45])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/interface` `config.py`
  ([source][ref-46])
- [`framework_imports.py`][ref-47]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke` `control.py`
  ([source][ref-48])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli` `commit_messages.py`
  ([source][ref-49])
- [`compat.py`][ref-50]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability`
  `module_boundary.py` ([source][ref-51])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability`
  `public_api.py` ([source][ref-52])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability`
  `cross_platform.py` ([source][ref-53])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `dependencies/consistency.py` ([source][ref-54])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli` `dependencies/floor.py`
  ([source][ref-55])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality`
  `diff_coverage.py` ([source][ref-56])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-57])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/governance/integrity` `contracts.py`
  ([source][ref-58])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-59])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-60])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-61])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-62])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/governance/naming/naming.py`
  ([source][ref-63])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-64])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/governance/registry` `validation.py`
  ([source][ref-65])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-66])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-67])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `execution/boundary.py` ([source][ref-68])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format` `selection.py`
  ([source][ref-69])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format`
  `template_schema.py` ([source][ref-70])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/governance/navigation` `path_guidance.py`
  ([source][ref-71])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config` `ini_syntax.py`
  ([source][ref-72])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `imports/contracts.py` ([source][ref-73])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/boundaries` `imports.py`
  ([source][ref-74])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `dependencies/lock_markers.py` ([source][ref-75])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-76])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-77])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-78])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-79])
- `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations` `render_contract.py`
  ([source][ref-80])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py`
  ([source][ref-81])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-82])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `dependencies/module_contracts.py` ([source][ref-83])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout`
  `module_layout.py` ([source][ref-84])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-85])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance`
  `policy/boundaries/residue.py` ([source][ref-86])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts`
  `noncanonical.py` ([source][ref-87])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `dependencies/optional/usage.py` ([source][ref-88])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `dependencies/optional/extras.py` ([source][ref-89])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/build.py`
  ([source][ref-90])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/layout/pkgdata.py`
  ([source][ref-91])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata` `consistency.py`
  ([source][ref-92])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks`
  `command_surfaces/pipeline_specs.py` ([source][ref-93])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli` `plugin_manifest_schema.py`
  ([source][ref-94])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability` `py36.py`
  ([source][ref-95])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout`
  `package_pyproject.py` ([source][ref-96])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `callables/requirements.py` ([source][ref-97])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/schema/control.py`
  ([source][ref-98])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/locations.py`
  ([source][ref-99])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/uris/control.py`
  ([source][ref-100])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts` `root.py`
  ([source][ref-101])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `command_surfaces/literals.py` ([source][ref-102])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli` `sections.py`
  ([source][ref-103])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli` `root_sections.py`
  ([source][ref-104])
- [`spec_deltas.py`][ref-105]
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/ssot_metadata.py`
  ([source][ref-106])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/superseded_adr_refs.py`
  ([source][ref-107])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout` `tests.py`
  ([source][ref-108])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli`
  `dependencies/assembly_contracts.py` ([source][ref-109])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli` `tools_state.py`
  ([source][ref-110])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `types/typevars.py` ([source][ref-111])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout` `var.py`
  ([source][ref-112])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py`
  ([source][ref-113])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries`
  `privacy/imports.py` ([source][ref-114])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance`
  `policy/authority/registry.py` ([source][ref-115])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/cli/sync.py`
  ([source][ref-116])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/cli/create.py`
  ([source][ref-117])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py` ([source][ref-118])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/completions.py`
  ([source][ref-119])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/dev.py`
  ([source][ref-120])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli` `optional_groups.py`
  ([source][ref-121])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata` `requirements.py`
  ([source][ref-122])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/layout` `pyproject.py`
  ([source][ref-123])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli` `generate.py`
  ([source][ref-124])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/registry.py`
  ([source][ref-125])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/tool/control.py`
  ([source][ref-126])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli`
  `fast_forward_master.py` ([source][ref-127])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/setup_git.py`
  ([source][ref-128])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  ([source][ref-129])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  ([source][ref-130])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/metadata/add_dates.py` ([source][ref-131])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([source][ref-132])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize` `__main__.py`
  ([source][ref-133])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent`
  `__main__.py` ([source][ref-134])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker` `services.py`
  ([source][ref-135])
- [`packages/di-effect-tooling/src/di_effect_tooling/docs/changes/classify.py`][ref-136]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/artifacts/cleanup.py` ([source][ref-137])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([source][ref-138])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/diff.py`
  ([source][ref-139])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py`
  ([source][ref-140])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting` `format_migration.py`
  ([source][ref-141])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/navigation/toctree.py` ([source][ref-142])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/guidelines/bundle.py` ([source][ref-143])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  ([source][ref-144])
- `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations` `service_evidence.py`
  ([source][ref-145])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly`
  `full/projection.py` ([source][ref-146])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly`
  `full/projection.py` ([source][ref-147])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([source][ref-148])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/container/__main__.py`
  ([source][ref-149])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py`
  ([source][ref-150])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin` `__main__.py`
  ([source][ref-151])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin` `commands.py`
  ([source][ref-152])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime`
  `governance_cycle/__main__.py` ([source][ref-153])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
  ([source][ref-154])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality` `bom.py`
  ([source][ref-155])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown` `compact_metrics.py`
  ([source][ref-156])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/eof.py`
  ([source][ref-157])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown` `reference_breaks.py`
  ([source][ref-158])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown` `thematic_breaks.py`
  ([source][ref-159])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/mermaid` `inline_renderer.py`
  ([source][ref-160])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/mermaid` `long_labels.py`
  ([source][ref-161])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/mermaid/spacing.py`
  ([source][ref-162])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/normalization` `cli.py`
  ([source][ref-163])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/layout/normalization` `var_state.py`
  ([source][ref-164])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/layout/normalization` `var_state.py`
  ([source][ref-165])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime` `lifecycle_audit.py`
  ([source][ref-166])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/structure/rebalance.py` ([source][ref-167])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/validation` `scope.py`
  ([source][ref-168])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly`
  `full/projection.py` ([source][ref-169])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly`
  `full/projection.py` ([source][ref-170])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent`
  `__main__.py` ([source][ref-171])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker` `__main__.py`
  ([source][ref-172])
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/scaffold/module.py`][ref-173]
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/scaffold/module.py`][ref-174]
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/placeholders.py`
  ([source][ref-175])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py`
  ([source][ref-176])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks` `__main__.py`
  ([source][ref-177])
- `packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/runtime/container.py`
  ([source][ref-178])
- `packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/runtime/container.py`
  ([source][ref-179])
- `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations` `service_evidence.py`
  ([source][ref-180])
- `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/smoke/run.py`
  ([source][ref-181])
- noncanonical root command-tree entry
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py`][ref-182]
- `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/agentic` `ci_gate.py`
  ([source][ref-183])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/agentic` `pipeline.py`
  ([source][ref-184])
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution` `agentic_workflow.py`
  ([source][ref-185])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli` `architecture_graphs.py`
  ([source][ref-186])
- [`packages/di-effect-tooling/src/di_effect_tooling/lint/cli/bandit.py`][ref-187]
- [`packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmarks.py`][ref-188]
- [`packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py`][ref-189]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/control.py`
  ([source][ref-190])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py` ([source][ref-191])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting` `control.py`
  ([source][ref-192])
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/snapshots/daily` `control.py`
  ([source][ref-193])
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery` `control.py`
  ([source][ref-194])
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery` `control.py`
  ([source][ref-195])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/agentic`
  `workflow/control.py` ([source][ref-196])
- [`packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/run.py`][ref-197]
- [`packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/fast.py`][ref-198]
- `packages/di-effect-tooling/src/di_effect_tooling/python/cli/docformatter.py` ([source][ref-199])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/control.py`
  ([source][ref-200])
- [`packages/di-effect-tooling/src/di_effect_tooling/docs/cli/build.py`][ref-201]
- `packages/di-effect-tooling/src/di_effect_tooling/python/cli/docstr_coverage.py`
  ([source][ref-202])
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/examples.py`
  ([source][ref-203])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py`
  ([source][ref-204])
- `packages/di-effect-tooling/src/di_effect_tooling/lint/cli/gitleaks_local.py` ([source][ref-205])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/grimp.py`
  ([source][ref-206])
- [`apply.py`][ref-207]
- `packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py` ([source][ref-208])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/integration/cli/stack.py`
  ([source][ref-209])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/integration/cli/suite.py`
  ([source][ref-210])
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py`
  ([source][ref-211])
- [`packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/cli/run.py`][ref-212]
- noncanonical root command-tree entry
- `packages/di-effect-tooling/src/di_effect_tooling/docs/mermaid/layout_compare.py`
  ([source][ref-213])
- [`packages/di-effect-tooling/src/di_effect_tooling/docs/mermaid/render.py`][ref-214]
- [`packages/di-effect-tooling/src/di_effect_tooling/tests/cli/mutation.py`][ref-215]
- `packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py` ([source][ref-216])
- [`packages/di-effect-tooling/src/di_effect_tooling/lint/cli/pip_audit.py`][ref-217]
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][ref-218]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/pyan.py`
  ([source][ref-220])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/pydeps.py`
  ([source][ref-221])
- [`packages/di-effect-tooling/src/di_effect_tooling/python/cli/pydoclint.py`][ref-222]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/pyreverse.py`
  ([source][ref-223])
- [`packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py`][ref-224]
- [`packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/tox.py`][ref-225]
- [`packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py`][ref-226]
- `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/prose/vale.py` ([source][ref-227])
- `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/orchestration`
  `cli/web_flask.py` ([source][ref-228])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts`
  `noncanonical.py` ([source][ref-229])
- [`tests/integration/di_effect_adapters/test_db_connectors_integration.py`][ref-230]
- [`examples/data_ingestion/connectors/dataframe.py`][ref-231]
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py`][ref-232]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli` `runbook_inventory.py`
  ([source][ref-233])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync`
  `format_selection_guide.py` ([source][ref-234])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py`
  ([source][ref-235])
- `packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration`
  `projections/examples.py` ([source][ref-236])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build` `sync_targets.py`
  ([source][ref-237])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency`
  `sync_metadata.py` ([source][ref-238])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency`
  `sync_policy.py` ([source][ref-239])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/sync/lists.py`
  ([source][ref-240])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync`
  `design_doc_counts.py` ([source][ref-241])

### Appendix G: Package Inventory (15 package README entrypoints)

- [`packages/di-effect-adapters/README.md`][ref-242]
- [`packages/di-effect-ai/README.md`](../../../packages/di-effect-ai/README.md)
- [`packages/di-effect-cli/README.md`](../../../packages/di-effect-cli/README.md)
- [`packages/di-effect-compat/README.md`](../../../packages/di-effect-compat/README.md)
- [`packages/di-effect-contracts/README.md`][ref-243]
- [`packages/di-effect-core/README.md`](../../../packages/di-effect-core/README.md)
- [`packages/di-effect-data/README.md`](../../../packages/di-effect-data/README.md)
- [`packages/di-effect-governance/README.md`][ref-244]
- [`packages/di-effect-observability/README.md`][ref-245]
- [`packages/di-effect-orchestration/README.md`][ref-246]
- [`packages/di-effect-security/README.md`][ref-247]
- [`packages/di-effect-stdlib/README.md`](../../../packages/di-effect-stdlib/README.md)
- [`packages/di-effect-surface/README.md`][ref-248]
- [`packages/di-effect-test/README.md`](../../../packages/di-effect-test/README.md)
- [`packages/di-effect-tooling/README.md`][ref-249]

[ref-1]: ../../../.config/tooling/repo/cli_framework.toml
[ref-10]: ../../../.config/tooling/repo/doc_naming.toml
[ref-100]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/uris/control.py
[ref-101]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/root.py
[ref-102]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/command_surfaces/literals.py
[ref-103]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py
[ref-104]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/root_sections.py
[ref-105]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/spec_deltas.py
[ref-106]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/ssot_metadata.py
[ref-107]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/superseded_adr_refs.py
[ref-108]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/filesystem/tests.py
[ref-109]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/assembly_contracts.py
[ref-11]: ../../../.config/tooling/repo/doc_native_markdown.toml
[ref-110]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/tools_state.py
[ref-111]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/types/typevars.py
[ref-112]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/filesystem/var.py
[ref-113]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-114]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/privacy/imports.py
[ref-115]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/registry.py
[ref-116]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/cli/sync.py
[ref-117]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/cli/create.py
[ref-118]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/host_env/__main__.py
[ref-119]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/completions.py
[ref-12]: ../../../.config/tooling/repo/doc_registry.toml
[ref-120]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/dev.py
[ref-121]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/requirements/cli/optional_groups.py
[ref-122]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/requirements.py
[ref-123]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/layout/pyproject.py
[ref-124]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/generate.py
[ref-125]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/registry.py
[ref-126]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/tool/control.py
[ref-127]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/fast_forward_master.py
[ref-128]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/setup_git.py
[ref-129]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-13]: ../../../.config/tooling/repo/doc_uniqueness.toml
[ref-130]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-131]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/metadata/add_dates.py
[ref-132]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-133]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/__main__.py
[ref-134]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
[ref-135]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/services.py
[ref-136]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/changes/classify.py
[ref-137]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/artifacts/cleanup.py
[ref-138]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-139]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/diff.py
[ref-14]: ../../../.config/tooling/repo/execution_boundary.toml
[ref-140]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py
[ref-141]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/format_migration.py
[ref-142]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/navigation/toctree.py
[ref-143]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/guidelines/bundle.py
[ref-144]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-145]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/service_evidence.py
[ref-146]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/full/projection.py
[ref-147]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/full/projection.py
[ref-148]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-149]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/container/__main__.py
[ref-15]: ../../../.config/tooling/repo/format_selection.toml
[ref-150]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py
[ref-151]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin/__main__.py
[ref-152]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/admin/commands.py
[ref-153]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/governance_cycle/__main__.py
[ref-154]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
[ref-155]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality/bom.py
[ref-156]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/compact_metrics.py
[ref-157]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/eof.py
[ref-158]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/reference_breaks.py
[ref-159]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/markdown/thematic_breaks.py
[ref-16]: ../../../.config/tooling/repo/governance_reporting.toml
[ref-160]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/mermaid/inline_renderer.py
[ref-161]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/mermaid/long_labels.py
[ref-162]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/normalize/mermaid/spacing.py
[ref-163]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/normalization/cli.py
[ref-164]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/layout/normalization/var_state.py
[ref-165]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/layout/normalization/var_state.py
[ref-166]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/lifecycle_audit.py
[ref-167]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/structure/rebalance.py
[ref-168]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/validation/scope.py
[ref-169]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/full/projection.py
[ref-17]: ../../../.config/tooling/repo/lint_gates.toml
[ref-170]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/full/projection.py
[ref-171]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent/__main__.py
[ref-172]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/worker/__main__.py
[ref-173]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/scaffold/module.py
[ref-174]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/scaffold/module.py
[ref-175]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/placeholders.py
[ref-176]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-177]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/automation/auto_blocks/__main__.py
[ref-178]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/runtime/container.py
[ref-179]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tools/airflow/runtime/container.py
[ref-18]: ../../../.config/tooling/repo/noncanonical_artifact_paths.toml
[ref-180]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/service_evidence.py
[ref-181]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/smoke/run.py
[ref-182]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/act.py
[ref-183]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/agentic/ci_gate.py
[ref-184]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/agentic/pipeline.py
[ref-185]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/agentic_workflow.py
[ref-186]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/architecture_graphs.py
[ref-187]: ../../../packages/di-effect-tooling/src/di_effect_tooling/lint/cli/bandit.py
[ref-188]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmarks.py
[ref-189]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py
[ref-19]: ../../../.config/tooling/repo/optional_dependencies.toml
[ref-190]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/control.py
[ref-191]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/pipeline/control.py
[ref-192]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/control.py
[ref-193]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/snapshots/daily/control.py
[ref-194]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py
[ref-195]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/delivery/control.py
[ref-196]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/automation/optimize/agentic/workflow/control.py
[ref-197]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/run.py
[ref-198]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/cli/fast.py
[ref-199]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/docformatter.py
[ref-2]: ../../../.config/tooling/repo/commit_message.toml
[ref-20]: ../../../.config/tooling/repo/package_build_targets.toml
[ref-200]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/docos/rollout/control.py
[ref-201]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/cli/build.py
[ref-202]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/docstr_coverage.py
[ref-203]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/examples.py
[ref-204]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/emulation/gitlab_local.py
[ref-205]: ../../../packages/di-effect-tooling/src/di_effect_tooling/lint/cli/gitleaks_local.py
[ref-206]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/grimp.py
[ref-207]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-208]: ../../../packages/di-effect-tooling/src/di_effect_tooling/lint/cli/import_linter.py
[ref-209]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/integration/cli/stack.py
[ref-21]: ../../../.config/tooling/repo/package_data_layout.toml
[ref-210]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/integration/cli/suite.py
[ref-211]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py
[ref-212]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/cli/run.py
[ref-213]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/mermaid/layout_compare.py
[ref-214]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/mermaid/render.py
[ref-215]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/mutation.py
[ref-216]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/__main__.py
[ref-217]: ../../../packages/di-effect-tooling/src/di_effect_tooling/lint/cli/pip_audit.py
[ref-218]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
[ref-22]: ../../../.config/tooling/repo/package_metadata.toml
[ref-220]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/pyan.py
[ref-221]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/pydeps.py
[ref-222]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/pydoclint.py
[ref-223]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/pyreverse.py
[ref-224]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py
[ref-225]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/tox.py
[ref-226]: ../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py
[ref-227]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/prose/vale.py
[ref-228]: ../../../packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/orchestration/cli/web_flask.py
[ref-229]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/noncanonical.py
[ref-23]: ../../../.config/tooling/repo/pipeline_specs.toml
[ref-230]: ../../../tests/integration/di_effect_adapters/test_db_connectors_integration.py
[ref-231]: ../../../examples/data_ingestion/connectors/dataframe.py
[ref-232]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py
[ref-233]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/cli/runbook_inventory.py
[ref-234]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync/format_selection_guide.py
[ref-235]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/ide/control.py
[ref-236]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/configuration/projections/examples.py
[ref-237]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build/sync_targets.py
[ref-238]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency/sync_metadata.py
[ref-239]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/consistency/sync_policy.py
[ref-24]: ../../../.config/tooling/repo/py36_compat.toml
[ref-240]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/sync/lists.py
[ref-241]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/sync/design_doc_counts.py
[ref-242]: ../../../packages/di-effect-adapters/README.md
[ref-243]: ../../../packages/di-effect-contracts/README.md
[ref-244]: ../../../packages/di-effect-governance/README.md
[ref-245]: ../../../packages/di-effect-observability/README.md
[ref-246]: ../../../packages/di-effect-orchestration/README.md
[ref-247]: ../../../packages/di-effect-security/README.md
[ref-248]: ../../../packages/di-effect-surface/README.md
[ref-249]: ../../../packages/di-effect-tooling/README.md
[ref-25]: ../../../.config/tooling/repo/resource_rules.toml
[ref-26]: ../../../.config/tooling/repo/root_artifacts.toml
[ref-27]: ../../../.config/tooling/repo/command_literals.toml
[ref-28]: ../../../.config/tooling/repo/section_governance.toml
[ref-29]: ../../../.config/tooling/repo/spec_deltas.toml
[ref-3]: ../../../.config/tooling/repo/python_portability_authority.toml
[ref-30]: ../../../.config/lint/markdown/.markdownlint-cli2.yaml
[ref-31]: ../../../.config/lint/python/docstr-coverage-strict.yaml
[ref-32]: ../../../.config/lint/python/docstr-coverage.yaml
[ref-33]: ../../../.config/lint/python/import-linter.ini
[ref-34]: ../../../.config/ci/cross-platform-portability.toml
[ref-35]: ../../../.config/ci/github-actions.yml.template
[ref-36]: ../../../.config/ci/gitlab-ci.local.matrix.yml
[ref-37]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/planning.py
[ref-38]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/command.py
[ref-39]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_baseline.py
[ref-4]: ../../../.config/tooling/repo/config_layout.toml
[ref-40]: ../../../packages/di-effect-tooling/src/di_effect_tooling/tests/cli/benchmark_compare.py
[ref-41]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/adr_code_links.py
[ref-42]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/quality/adr_metadata.py
[ref-43]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality/bom.py
[ref-44]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/ci/cli/templates.py
[ref-45]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/completions.py
[ref-46]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/interface/config.py
[ref-47]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/interface/framework.py
[ref-48]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/smoke/control.py
[ref-49]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/commit_messages.py
[ref-5]: ../../../.config/tooling/repo/diff_coverage.toml
[ref-50]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/imports/portability.py
[ref-51]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/module_boundary.py
[ref-52]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/public_api.py
[ref-53]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/cross_platform.py
[ref-54]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/consistency.py
[ref-55]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/floor.py
[ref-56]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/quality/diff_coverage.py
[ref-57]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-58]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/governance/integrity/contracts.py
[ref-59]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-6]: ../../../.config/tooling/repo/doc_anchors.toml
[ref-60]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-61]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-62]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-63]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/governance/naming/naming.py
[ref-64]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-65]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/governance/registry/validation.py
[ref-66]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-67]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-68]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/execution/boundary.py
[ref-69]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format/selection.py
[ref-7]: ../../../.config/tooling/repo/doc_format.toml
[ref-70]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/format/template_schema.py
[ref-71]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/governance/navigation/path_guidance.py
[ref-72]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/config/ini_syntax.py
[ref-73]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/imports/contracts.py
[ref-74]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/boundaries/imports.py
[ref-75]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/lock_markers.py
[ref-76]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-77]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-78]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-79]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-8]: ../../../.config/tooling/repo/doc_freshness.toml
[ref-80]: ../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/operations/render_contract.py
[ref-81]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/content.py
[ref-82]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-83]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/module_contracts.py
[ref-84]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/module_layout.py
[ref-85]: ../../../packages/di-effect-tooling/src/di_effect_tooling/docs/checks/commands/quality.py
[ref-86]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/boundaries/residue.py
[ref-87]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/artifacts/noncanonical.py
[ref-88]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/optional/usage.py
[ref-89]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/dependencies/optional/extras.py
[ref-9]: ../../../.config/tooling/repo/doc_metrics.toml
[ref-90]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/build.py
[ref-91]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/layout/pkgdata.py
[ref-92]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/metadata/consistency.py
[ref-93]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/pipeline_specs.py
[ref-94]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/plugin_manifest_schema.py
[ref-95]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/py36.py
[ref-96]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/pyproject/package_pyproject.py
[ref-97]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/boundaries/callables/requirements.py
[ref-98]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/schema/control.py
[ref-99]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/cli/locations.py
