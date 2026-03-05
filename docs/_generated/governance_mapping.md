# Governance Mapping

- Generated at (UTC): 2026-03-05T14:43:49Z
- Total policies: 32
- Mapping coverage: 100.0%
- Policies with checks: 2
- Policies with policy modules: 32

---

## Policy Matrix

| Policy                               | Label                                 | Refs | Check | Module | Status |
| ------------------------------------ | ------------------------------------- | ---: | ----- | ------ | ------ |
| `section_governance.toml`            | section governance policy             |    5 | yes   | yes    | ok     |
| `format_selection.toml`              | format selection policy               |    2 | no    | yes    | review |
| `format_exceptions.toml`             | format exception registry             |    2 | no    | yes    | review |
| `section_governance_exceptions.toml` | section governance exception registry |    2 | yes   | yes    | ok     |
| `owners.toml`                        | owner mapping registry                |    2 | no    | yes    | review |
| `lint_gates.toml`                    | lint/doc gates policy                 |    2 | no    | yes    | review |
| `execution_boundary.toml`            | execution boundary policy             |    2 | no    | yes    | review |
| `config_layout.toml`                 | config layout policy                  |    1 | no    | yes    | review |
| `commit_message.toml`                | commit message policy                 |    2 | no    | yes    | review |
| `doc_naming.toml`                    | doc naming policy                     |    2 | no    | yes    | review |
| `root_artifacts.toml`                | root artifacts policy                 |    2 | no    | yes    | review |
| `spec_deltas.toml`                   | spec deltas policy                    |    2 | no    | yes    | review |
| `layout.toml`                        | repo layout policy                    |    3 | no    | yes    | review |
| `resource_rules.toml`                | resource rules policy                 |    2 | no    | yes    | review |
| `script_literals.toml`               | script literals policy                |    2 | no    | yes    | review |
| `cli_framework.toml`                 | cli framework policy                  |    2 | no    | yes    | review |
| `diff_coverage.toml`                 | diff coverage policy                  |    2 | no    | yes    | review |
| `doc_format.toml`                    | doc format policy                     |    2 | no    | yes    | review |
| `compat_imports.toml`                | compat imports policy                 |    2 | no    | yes    | review |
| `doc_registry.toml`                  | doc registry policy                   |    2 | no    | yes    | review |
| `optional_dependencies.toml`         | optional dependencies policy          |    2 | no    | yes    | review |
| `artifacts.toml`                     | artifacts policy                      |    3 | no    | yes    | review |
| `doc_freshness.toml`                 | doc freshness policy                  |    2 | no    | yes    | review |
| `pipeline_specs.toml`                | pipeline specs policy                 |    2 | no    | yes    | review |
| `doc_size.toml`                      | doc size policy                       |    2 | no    | yes    | review |
| `doc_metrics.toml`                   | doc metrics policy                    |    2 | no    | yes    | review |
| `doc_uniqueness.toml`                | doc uniqueness policy                 |    2 | no    | yes    | review |
| `package_build_targets.toml`         | package build targets policy          |    2 | no    | yes    | review |
| `package_data_layout.toml`           | package data layout policy            |    2 | no    | yes    | review |
| `noncanonical_artifact_paths.toml`   | noncanonical artifact paths policy    |    2 | no    | yes    | review |
| `governance_reporting.toml`          | governance reporting policy           |    2 | no    | yes    | review |
| `py36_compat.toml`                   | python 3.6 compatibility policy       |    2 | no    | yes    | review |

---

## Reference Details

### `section_governance.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py`
- `scripts/checks/check_section_governance.py`
- `scripts/checks/check_section_headers.py`
- `scripts/maintenance/generate_governance_weekly_report.py`

### `format_selection.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/format/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_format_selection.py`

### `format_exceptions.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/format/exceptions.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`

### `section_governance_exceptions.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `scripts/checks/check_section_governance.py`

### `owners.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `scripts/maintenance/format_migration_audit.py`

### `lint_gates.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`

### `execution_boundary.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/execution_boundary_policy.py`
- Missing expected refs:
- `scripts/checks/check_execution_boundary.py`

### `config_layout.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_config_layout.py`

### `commit_message.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/commit_message_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`

### `doc_naming.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_naming_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_naming.py`

### `root_artifacts.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`
- Missing expected refs:
- `scripts/checks/check_root_artifacts.py`

### `spec_deltas.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/spec_deltas_policy.py`
- Missing expected refs:
- `scripts/checks/check_spec_deltas.py`

### `layout.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/layout_config.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`

### `resource_rules.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource_rules_policy.py`

### `script_literals.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/script_literals_policy.py`
- Missing expected refs:
- `scripts/checks/check_script_literals.py`

### `cli_framework.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/cli_framework_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_cli_framework.py`

### `diff_coverage.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/diff_coverage_policy.py`
- Missing expected refs:
- `scripts/checks/check_diff_coverage.py`

### `doc_format.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_format_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_format.py`

### `compat_imports.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_imports_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_compat_imports.py`

### `doc_registry.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_registry_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_registry.py`

### `optional_dependencies.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/optional_dependencies_policy.py`
- Missing expected refs:
- `scripts/checks/check_optional_dependencies.py`

### `artifacts.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/root_artifacts_policy.py`

### `doc_freshness.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_freshness_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_freshness.py`

### `pipeline_specs.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/pipeline_specs_policy.py`
- Missing expected refs:
- `scripts/checks/check_pipeline_specs.py`

### `doc_size.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_size_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_size.py`

### `doc_metrics.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_metrics_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_metrics.py`

### `doc_uniqueness.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/doc_uniqueness_policy.py`
- Missing expected refs:
- `scripts/checks/check_doc_uniqueness.py`

### `package_build_targets.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_build_targets_policy.py`
- Missing expected refs:
- `scripts/checks/check_package_build_targets.py`

### `package_data_layout.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package_data_layout_policy.py`
- Missing expected refs:
- `scripts/checks/check_package_data_layout.py`

### `noncanonical_artifact_paths.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/noncanonical_artifact_paths_policy.py`
- Missing expected refs:
- `scripts/checks/check_noncanonical_artifact_paths.py`

### `governance_reporting.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_reporting_policy.py`

### `py36_compat.toml`

- `packages/di-effect-tooling/src/di_effect_tooling/repo/config_layout_policy.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/py36_compat_policy.py`
- Missing expected refs:
- `scripts/checks/check_py36_compat.py`
