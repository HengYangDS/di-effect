# Governance Mapping

- Total policies: 47
- Mapping coverage: 100.0%
- Policies with checks: 39
- Policies with policy modules: 46
- Policies with enforcement surfaces: 46
- Policies with explicit refs: 47
- Policies with structural refs: 36
- Module-only policies: 7

---

## Policy Matrix

| Policy                               | Label                              | Refs | Check | Module | Status |
| ------------------------------------ | ---------------------------------- | ---: | ----- | ------ | ------ |
| `section_governance.toml`            | section governance policy          |    3 | yes   | yes    | ok     |
| `format_selection.toml`              | format selection policy            |    2 | yes   | yes    | ok     |
| `owners.toml`                        | owner mapping registry             |    1 | no    | no     | review |
| `lint_gates.toml`                    | lint/doc gates policy              |    2 | no    | yes    | module |
| `execution_boundary.toml`            | execution boundary policy          |    2 | yes   | yes    | ok     |
| `bom.toml`                           | bom check policy                   |    2 | yes   | yes    | ok     |
| `config_layout.toml`                 | config layout policy               |    2 | yes   | yes    | ok     |
| `action_profile_contracts.toml`      | action profile contracts           |    2 | yes   | yes    | ok     |
| `commit_message.toml`                | commit message policy              |    1 | no    | yes    | module |
| `ci_template_consistency.toml`       | ci template consistency policy     |    2 | yes   | yes    | ok     |
| `doc_naming.toml`                    | doc naming policy                  |    4 | yes   | yes    | ok     |
| `root_artifacts.toml`                | root artifacts policy              |    2 | yes   | yes    | ok     |
| `spec_deltas.toml`                   | spec deltas policy                 |    2 | yes   | yes    | ok     |
| `layout.toml`                        | repo layout policy                 |    3 | no    | yes    | module |
| `resource_rules.toml`                | resource rules policy              |    1 | no    | yes    | module |
| `script_literals.toml`               | script literals policy             |    2 | yes   | yes    | ok     |
| `json_rendering.toml`                | json rendering policy              |    2 | yes   | yes    | ok     |
| `deptry.toml`                        | deptry policy                      |    3 | no    | yes    | module |
| `path_resolution_wrappers.toml`      | path resolution wrapper policy     |    2 | yes   | yes    | ok     |
| `script_private_access.toml`         | script private access policy       |    2 | yes   | yes    | ok     |
| `cli_framework.toml`                 | cli framework policy               |    2 | yes   | yes    | ok     |
| `cli_config.toml`                    | cli config policy                  |    2 | yes   | yes    | ok     |
| `diff_coverage.toml`                 | diff coverage policy               |    3 | yes   | yes    | ok     |
| `doc_format.toml`                    | doc format policy                  |    2 | yes   | yes    | ok     |
| `compat_imports.toml`                | compat imports policy              |    2 | yes   | yes    | ok     |
| `compat_public_api.toml`             | compat public api policy           |    2 | yes   | yes    | ok     |
| `compat_capability_authority.toml`   | compat capability authority policy |    2 | yes   | yes    | ok     |
| `markdown_lint.toml`                 | markdown lint policy               |    2 | yes   | yes    | ok     |
| `import_boundary_contracts.toml`     | import boundary contracts          |    2 | yes   | yes    | ok     |
| `assembly_dependency_contracts.toml` | assembly dependency contracts      |    2 | yes   | yes    | ok     |
| `module_dependency_contracts.toml`   | module dependency contracts        |    2 | yes   | yes    | ok     |
| `doc_registry.toml`                  | doc registry policy                |    2 | yes   | yes    | ok     |
| `optional_dependencies.toml`         | optional dependencies policy       |    2 | yes   | yes    | ok     |
| `artifacts.toml`                     | artifacts policy                   |    2 | no    | yes    | module |
| `doc_freshness.toml`                 | doc freshness policy               |    2 | yes   | yes    | ok     |
| `pipeline_specs.toml`                | pipeline specs policy              |    2 | yes   | yes    | ok     |
| `doc_size.toml`                      | doc size policy                    |    2 | yes   | yes    | ok     |
| `doc_metrics.toml`                   | doc metrics policy                 |    2 | yes   | yes    | ok     |
| `doc_uniqueness.toml`                | doc uniqueness policy              |    2 | yes   | yes    | ok     |
| `doc_anchors.toml`                   | doc anchors policy                 |    2 | yes   | yes    | ok     |
| `doc_native_markdown.toml`           | doc native markdown policy         |    2 | yes   | yes    | ok     |
| `package_build_targets.toml`         | package build targets policy       |    2 | yes   | yes    | ok     |
| `package_data_layout.toml`           | package data layout policy         |    2 | yes   | yes    | ok     |
| `package_metadata.toml`              | package metadata policy            |    2 | yes   | yes    | ok     |
| `noncanonical_artifact_paths.toml`   | noncanonical artifact paths policy |    2 | yes   | yes    | ok     |
| `governance_reporting.toml`          | governance reporting policy        |    1 | no    | yes    | module |
| `py36_compat.toml`                   | python 3.6 compatibility policy    |    2 | yes   | yes    | ok     |

---

## Reference Details

### `section_governance.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py`
- `scripts/maintenance/generate_governance_weekly_report.py`
- `scripts/checks/check_section_governance.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance_policy.py`
- `scripts/maintenance/generate_governance_weekly_report.py`
- Structural refs:
- `scripts/checks/check_section_governance.py`

### `format_selection.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`
- `scripts/checks/check_format_selection.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`
- Structural refs:
- `scripts/checks/check_format_selection.py`

### `owners.toml`

- Combined refs:
- `scripts/maintenance/format_migration_audit.py`
- Explicit refs:
- `scripts/maintenance/format_migration_audit.py`

### `lint_gates.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`
- `scripts/run/policy/change_flags.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`
- `scripts/run/policy/change_flags.py`

### `execution_boundary.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py`
- `scripts/checks/check_execution_boundary.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py`
- Structural refs:
- `scripts/checks/check_execution_boundary.py`

### `bom.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/bom_policy.py`
- `scripts/checks/check_bom.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/bom_policy.py`
- Structural refs:
- `scripts/checks/check_bom.py`

### `config_layout.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `scripts/checks/check_config_layout.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- Structural refs:
- `scripts/checks/check_config_layout.py`

### `action_profile_contracts.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/action_profile_contracts_policy.py`
- `scripts/checks/check_action_profile_contracts.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/action_profile_contracts_policy.py`
- Structural refs:
- `scripts/checks/check_action_profile_contracts.py`

### `commit_message.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/commit_message_policy.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/commit_message_policy.py`

### `ci_template_consistency.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci_template_consistency_policy.py`
- `scripts/checks/check_ci_template_consistency.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/ci_template_consistency_policy.py`
- Structural refs:
- `scripts/checks/check_ci_template_consistency.py`

### `doc_naming.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py`
- `scripts/checks/check_doc_filename_casing.py`
- `scripts/checks/check_doc_naming.py`
- `scripts/run/policy/change_flags.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py`
- `scripts/checks/check_doc_filename_casing.py`
- `scripts/checks/check_doc_naming.py`
- `scripts/run/policy/change_flags.py`

### `root_artifacts.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- `scripts/checks/check_root_artifacts.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- Structural refs:
- `scripts/checks/check_root_artifacts.py`

### `spec_deltas.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py`
- `scripts/checks/check_spec_deltas.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py`
- Structural refs:
- `scripts/checks/check_spec_deltas.py`

### `layout.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/layout_config.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/layout_config.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`

### `resource_rules.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py`

### `script_literals.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_literals_policy.py`
- `scripts/checks/check_script_literals.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_literals_policy.py`
- Structural refs:
- `scripts/checks/check_script_literals.py`

### `json_rendering.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/json_rendering_policy.py`
- `scripts/checks/check_json_rendering.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/json_rendering_policy.py`
- Structural refs:
- `scripts/checks/check_json_rendering.py`

### `deptry.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/deptry_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py`
- `scripts/run/run_deptry.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/deptry_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py`
- `scripts/run/run_deptry.py`

### `path_resolution_wrappers.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/path_resolution_wrappers_policy.py`
- `scripts/checks/check_path_resolution_wrappers.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/path_resolution_wrappers_policy.py`
- Structural refs:
- `scripts/checks/check_path_resolution_wrappers.py`

### `script_private_access.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py`
- `scripts/checks/check_script_private_access.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_private_access_policy.py`
- Structural refs:
- `scripts/checks/check_script_private_access.py`

### `cli_framework.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_framework_policy.py`
- `scripts/checks/check_cli_framework.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_framework_policy.py`
- Structural refs:
- `scripts/checks/check_cli_framework.py`

### `cli_config.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_config_policy.py`
- `scripts/checks/check_cli_config.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_config_policy.py`
- Structural refs:
- `scripts/checks/check_cli_config.py`

### `diff_coverage.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py`
- `scripts/checks/check_diff_coverage.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py`
- Structural refs:
- `scripts/checks/check_diff_coverage.py`

### `doc_format.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py`
- `scripts/checks/check_doc_format.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py`
- Structural refs:
- `scripts/checks/check_doc_format.py`

### `compat_imports.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py`
- `scripts/checks/check_compat_imports.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py`
- Structural refs:
- `scripts/checks/check_compat_imports.py`

### `compat_public_api.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_public_api_policy.py`
- `scripts/checks/check_compat_public_api.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_public_api_policy.py`
- Structural refs:
- `scripts/checks/check_compat_public_api.py`

### `compat_capability_authority.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py`
- `scripts/checks/check_compat_capability_authority.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py`
- Structural refs:
- `scripts/checks/check_compat_capability_authority.py`

### `markdown_lint.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/markdown_lint_policy.py`
- `scripts/checks/check_markdown_lint.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/markdown_lint_policy.py`
- Structural refs:
- `scripts/checks/check_markdown_lint.py`

### `import_boundary_contracts.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/import_boundary_contracts_policy.py`
- `scripts/checks/check_import_boundary_contracts.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/import_boundary_contracts_policy.py`
- `scripts/checks/check_import_boundary_contracts.py`

### `assembly_dependency_contracts.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py`
- `scripts/checks/check_assembly_dependency_contracts.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/assembly_dependency_contracts_policy.py`
- Structural refs:
- `scripts/checks/check_assembly_dependency_contracts.py`

### `module_dependency_contracts.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/module_dependency_contracts_policy.py`
- `scripts/checks/check_module_dependency_contracts.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/module_dependency_contracts_policy.py`
- `scripts/checks/check_module_dependency_contracts.py`

### `doc_registry.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py`
- `scripts/checks/check_doc_registry.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py`
- Structural refs:
- `scripts/checks/check_doc_registry.py`

### `optional_dependencies.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py`
- `scripts/checks/check_optional_dependencies.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py`
- Structural refs:
- `scripts/checks/check_optional_dependencies.py`

### `artifacts.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`

### `doc_freshness.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py`
- `scripts/checks/check_doc_freshness.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py`
- Structural refs:
- `scripts/checks/check_doc_freshness.py`

### `pipeline_specs.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py`
- `scripts/checks/check_pipeline_specs.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py`
- Structural refs:
- `scripts/checks/check_pipeline_specs.py`

### `doc_size.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_size_policy.py`
- `scripts/checks/check_doc_size.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_size_policy.py`
- Structural refs:
- `scripts/checks/check_doc_size.py`

### `doc_metrics.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py`
- `scripts/checks/check_doc_metrics.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py`
- Structural refs:
- `scripts/checks/check_doc_metrics.py`

### `doc_uniqueness.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py`
- `scripts/checks/check_doc_uniqueness.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py`
- Structural refs:
- `scripts/checks/check_doc_uniqueness.py`

### `doc_anchors.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_anchors_policy.py`
- `scripts/checks/check_doc_anchors.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_anchors_policy.py`
- Structural refs:
- `scripts/checks/check_doc_anchors.py`

### `doc_native_markdown.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_native_markdown_policy.py`
- `scripts/checks/check_doc_native_markdown.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_native_markdown_policy.py`
- Structural refs:
- `scripts/checks/check_doc_native_markdown.py`

### `package_build_targets.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py`
- `scripts/checks/check_package_build_targets.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py`
- Structural refs:
- `scripts/checks/check_package_build_targets.py`

### `package_data_layout.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- `scripts/checks/check_package_data_layout.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- Structural refs:
- `scripts/checks/check_package_data_layout.py`

### `package_metadata.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_metadata_policy.py`
- `scripts/checks/check_package_metadata.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_metadata_policy.py`
- Structural refs:
- `scripts/checks/check_package_metadata.py`

### `noncanonical_artifact_paths.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/noncanonical_artifact_paths_policy.py`
- `scripts/checks/check_noncanonical_artifact_paths.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/noncanonical_artifact_paths_policy.py`
- Structural refs:
- `scripts/checks/check_noncanonical_artifact_paths.py`

### `governance_reporting.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py`

### `py36_compat.toml`

- Combined refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py`
- `scripts/checks/check_py36_compat.py`
- Explicit refs:
- `packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py`
- Structural refs:
- `scripts/checks/check_py36_compat.py`
