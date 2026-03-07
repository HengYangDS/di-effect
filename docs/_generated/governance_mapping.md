# Governance Mapping

- Generated at (UTC): 2026-03-07T12:06:21Z
- Total policies: 45
- Mapping coverage: 100.0%
- Policies with checks: 1
- Policies with policy modules: 43

______________________________________________________________________

## Policy Matrix

| Policy                               | Label                                 | Refs | Check | Module | Status |
| ------------------------------------ | ------------------------------------- | ---: | ----- | ------ | ------ |
| `section_governance.toml`            | section governance policy             |    2 | no    | yes    | review |
| `format_selection.toml`              | format selection policy               |    1 | no    | yes    | review |
| `format_exceptions.toml`             | format exception registry             |    1 | no    | yes    | review |
| `section_governance_exceptions.toml` | section governance exception registry |    1 | no    | yes    | review |
| `owners.toml`                        | owner mapping registry                |    1 | no    | no     | review |
| `lint_gates.toml`                    | lint/doc gates policy                 |    2 | no    | no     | review |
| `execution_boundary.toml`            | execution boundary policy             |    1 | no    | yes    | review |
| `bom.toml`                           | bom check policy                      |    1 | no    | yes    | review |
| `config_layout.toml`                 | config layout policy                  |    1 | no    | yes    | review |
| `commit_message.toml`                | commit message policy                 |    1 | no    | yes    | review |
| `ci_template_consistency.toml`       | ci template consistency policy        |    1 | no    | yes    | review |
| `doc_naming.toml`                    | doc naming policy                     |    1 | no    | yes    | review |
| `root_artifacts.toml`                | root artifacts policy                 |    1 | no    | yes    | review |
| `spec_deltas.toml`                   | spec deltas policy                    |    1 | no    | yes    | review |
| `layout.toml`                        | repo layout policy                    |    3 | no    | yes    | review |
| `resource_rules.toml`                | resource rules policy                 |    1 | no    | yes    | review |
| `script_literals.toml`               | script literals policy                |    1 | no    | yes    | review |
| `path_resolution_wrappers.toml`      | path resolution wrapper policy        |    1 | no    | yes    | review |
| `script_private_access.toml`         | script private access policy          |    1 | no    | yes    | review |
| `cli_framework.toml`                 | cli framework policy                  |    1 | no    | yes    | review |
| `cli_config.toml`                    | cli config policy                     |    1 | no    | yes    | review |
| `diff_coverage.toml`                 | diff coverage policy                  |    1 | no    | yes    | review |
| `doc_format.toml`                    | doc format policy                     |    1 | no    | yes    | review |
| `compat_imports.toml`                | compat imports policy                 |    1 | no    | yes    | review |
| `compat_public_api.toml`             | compat public api policy              |    1 | no    | yes    | review |
| `markdown_lint.toml`                 | markdown lint policy                  |    1 | no    | yes    | review |
| `internal_imports.toml`              | internal imports policy               |    2 | yes   | yes    | ok     |
| `tier_dependencies.toml`             | tier dependencies policy              |    1 | no    | yes    | review |
| `doc_registry.toml`                  | doc registry policy                   |    1 | no    | yes    | review |
| `optional_dependencies.toml`         | optional dependencies policy          |    1 | no    | yes    | review |
| `artifacts.toml`                     | artifacts policy                      |    2 | no    | yes    | review |
| `doc_freshness.toml`                 | doc freshness policy                  |    1 | no    | yes    | review |
| `pipeline_specs.toml`                | pipeline specs policy                 |    1 | no    | yes    | review |
| `doc_size.toml`                      | doc size policy                       |    1 | no    | yes    | review |
| `doc_metrics.toml`                   | doc metrics policy                    |    1 | no    | yes    | review |
| `doc_uniqueness.toml`                | doc uniqueness policy                 |    1 | no    | yes    | review |
| `doc_anchors.toml`                   | doc anchors policy                    |    1 | no    | yes    | review |
| `doc_native_markdown.toml`           | doc native markdown policy            |    1 | no    | yes    | review |
| `package_build_targets.toml`         | package build targets policy          |    1 | no    | yes    | review |
| `package_data_layout.toml`           | package data layout policy            |    1 | no    | yes    | review |
| `package_metadata.toml`              | package metadata policy               |    1 | no    | yes    | review |
| `noncanonical_artifact_paths.toml`   | noncanonical artifact paths policy    |    1 | no    | yes    | review |
| `governance_reporting.toml`          | governance reporting policy           |    1 | no    | yes    | review |
| `py36_compat.toml`                   | python 3.6 compatibility policy       |    1 | no    | yes    | review |
| `ty_baseline.toml`                   | ty baseline policy                    |    1 | no    | yes    | review |

______________________________________________________________________

## Reference Details

### `section_governance.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py`
- `scripts/maintenance/generate_governance_weekly_report.py`
- Missing expected refs:
- `scripts/checks/check_section_governance.py`
- `scripts/checks/check_section_governance.py`

### `format_selection.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`
- Missing expected refs:
- `scripts/checks/check_format_selection.py`

### `format_exceptions.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py`

### `section_governance_exceptions.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py`
- Missing expected refs:
- `scripts/checks/check_section_governance.py`

### `owners.toml`

- `scripts/maintenance/format_migration_audit.py`

### `lint_gates.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`
- `scripts/run/run_policy.py`

### `execution_boundary.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py`
- Missing expected refs:
- `scripts/checks/check_execution_boundary.py`

### `bom.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/bom_policy.py`
- Missing expected refs:
- `scripts/checks/check_bom.py`

### `config_layout.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_config_layout.py`

### `commit_message.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/commit_message_policy.py`

### `ci_template_consistency.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci_template_consistency_policy.py`
- Missing expected refs:
- `scripts/checks/check_ci_template_consistency.py`

### `doc_naming.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_naming.py`

### `root_artifacts.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- Missing expected refs:
- `scripts/checks/check_root_artifacts.py`

### `spec_deltas.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py`
- Missing expected refs:
- `scripts/checks/check_spec_deltas.py`

### `layout.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/layout_config.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`

### `resource_rules.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py`

### `script_literals.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_literals_policy.py`
- Missing expected refs:
- `scripts/checks/check_script_literals.py`

### `path_resolution_wrappers.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/path_resolution_wrappers_policy.py`
- Missing expected refs:
- `scripts/checks/check_path_resolution_wrappers.py`

### `script_private_access.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py`
- Missing expected refs:
- `scripts/checks/check_script_private_access.py`

### `cli_framework.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_framework_policy.py`
- Missing expected refs:
- `scripts/checks/check_cli_framework.py`

### `cli_config.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_config_policy.py`
- Missing expected refs:
- `scripts/checks/check_cli_config.py`

### `diff_coverage.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py`
- Missing expected refs:
- `scripts/checks/check_diff_coverage.py`

### `doc_format.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_format.py`

### `compat_imports.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py`
- Missing expected refs:
- `scripts/checks/check_compat_imports.py`

### `compat_public_api.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_public_api_policy.py`
- Missing expected refs:
- `scripts/checks/check_compat_public_api.py`

### `markdown_lint.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/markdown_lint_policy.py`
- Missing expected refs:
- `scripts/checks/check_markdown_lint.py`

### `internal_imports.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/internal_imports_policy.py`
- `scripts/checks/check_internal_imports.py`

### `tier_dependencies.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/tier_dependencies_policy.py`
- Missing expected refs:
- `scripts/checks/check_tier_dependencies.py`

### `doc_registry.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_registry.py`

### `optional_dependencies.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py`
- Missing expected refs:
- `scripts/checks/check_optional_dependencies.py`

### `artifacts.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`

### `doc_freshness.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_freshness.py`

### `pipeline_specs.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py`
- Missing expected refs:
- `scripts/checks/check_pipeline_specs.py`

### `doc_size.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_size_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_size.py`

### `doc_metrics.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_metrics.py`

### `doc_uniqueness.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_uniqueness.py`

### `doc_anchors.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_anchors_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_anchors.py`

### `doc_native_markdown.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_native_markdown_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_native_markdown.py`

### `package_build_targets.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py`
- Missing expected refs:
- `scripts/checks/check_package_build_targets.py`

### `package_data_layout.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_package_data_layout.py`

### `package_metadata.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_metadata_policy.py`
- Missing expected refs:
- `scripts/checks/check_package_metadata.py`

### `noncanonical_artifact_paths.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/noncanonical_artifact_paths_policy.py`
- Missing expected refs:
- `scripts/checks/check_noncanonical_artifact_paths.py`

### `governance_reporting.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py`

### `py36_compat.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py`
- Missing expected refs:
- `scripts/checks/check_py36_compat.py`

### `ty_baseline.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/ty_baseline_policy.py`
- Missing expected refs:
- `scripts/checks/check_ty_baseline.py`
