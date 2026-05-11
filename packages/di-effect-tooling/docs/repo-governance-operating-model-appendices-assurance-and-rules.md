# Repository Governance Operating Model: Completeness Appendices (Part 2)

- **Status**: Active
- **Last Updated**: 2026-04-17
- **Reference map**: [Reference Guides Index](README.md)

Back: [Completeness Appendices Index](repo-governance-operating-model-appendices.md)

## Scope

Part 2 includes appendices H-K (tests, runtime policy modules, runbooks, rules).

### Appendix H: Policy-related Tests (33)

- [`tests/unit/di_effect_cli/test_run_policy.py`][ref-1]
- [`tests/unit/di_effect_core/test_policy.py`][ref-2]
- [`tests/unit/di_effect_data/policy/resolution/test_step_resolution.py`][ref-3]
- [`tests/unit/di_effect_core/test_runtime_cache.py`][ref-4]
- [`tests/unit/di_effect_tooling/test_artifacts_policy.py`][ref-5]
- [`tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py`][ref-6]
- [`tests/unit/di_effect_tooling/repo/test_commit_message_policy.py`][ref-7]
- [`tests/unit/di_effect_tooling/test_python_portability_authority_policy.py`][ref-8]
- [`tests/unit/di_effect_tooling/repo/config/test_layout_policy.py`][ref-9]
- [`tests/unit/di_effect_tooling/repo/test_diff_coverage_policy.py`][ref-10]
- [`tests/unit/di_effect_tooling/test_doc_format_policy.py`][ref-11]
- [`tests/unit/di_effect_tooling/test_doc_freshness_policy.py`][ref-12]
- [`tests/unit/di_effect_tooling/test_doc_metrics_policy.py`][ref-13]
- [`tests/unit/di_effect_tooling/test_doc_naming_policy.py`][ref-14]
- [`tests/unit/di_effect_tooling/test_doc_registry_policy.py`][ref-15]
- [`tests/unit/di_effect_tooling/test_doc_size_policy.py`][ref-16]
- [`tests/unit/di_effect_tooling/test_doc_uniqueness_policy.py`][ref-17]
- [`tests/unit/di_effect_tooling/repo/test_execution_boundary_policy.py`][ref-18]
- [`tests/unit/di_effect_tooling/test_lint_gate_policy.py`][ref-19]
- `tests/unit/di_effect_tooling/repo/test_noncanonical_artifact_paths_policy.py` ([source][ref-20])
- [`tests/unit/di_effect_tooling/repo/test_optional_dependencies_policy.py`][ref-21]
- [`tests/unit/di_effect_tooling/test_package_metadata.py`][ref-22]
- `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_package_pyproject.py`
  ([source][ref-23])
- [`tests/unit/di_effect_tooling/repo/test_pipeline_specs_policy.py`][ref-24]
- [`tests/unit/di_effect_tooling/test_policy_loader.py`][ref-25]
- [`tests/unit/di_effect_tooling/repo/test_py36_compat_policy.py`][ref-26]
- [`tests/unit/di_effect_tooling/repo/resource/test_governance.py`][ref-27]
- [`tests/unit/di_effect_tooling/repo/test_root_artifacts_policy.py`][ref-28]
- [`tests/unit/di_effect_tooling/repo/test_command_literals_policy.py`][ref-29]
- [`tests/unit/di_effect_tooling/repo/test_spec_deltas_policy.py`][ref-30]
- [`tests/unit/di_effect_tooling/repo/opportunity/test_command.py`][ref-31]
- `tests/unit/di_effect_tooling/repo/commands/checks/compat/module_boundary` `test_contracts.py`
  ([source][ref-32])

### Appendix I: Runtime Policy Modules (including loader, 29)

- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/cli`
  `_framework/policy.py` ([source][ref-33])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance`
  `commit_messages.py` ([source][ref-34])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability`
  `capability_authority_policy.py` ([source][ref-35])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/config/layout_policy.py` ([source][ref-36])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality` `diff_coverage.py`
  ([source][ref-37])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/content/anchors.py` ([source][ref-38])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/content/format.py` ([source][ref-39])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/freshness.py`
  ([source][ref-40])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/metrics.py` ([source][ref-41])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/naming` ([source][ref-42])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/registry`
  ([source][ref-43])
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/size.py`][ref-44]
- `packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/uniqueness.py`
  ([source][ref-45])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces`
  `execution/_boundary/policy/loading.py` ([source][ref-46])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/artifacts`
  `noncanonical_artifact_paths.py` ([source][ref-47])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality`
  `optional_dependencies.py` ([source][ref-48])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build` ([source][ref-49])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/package/layout/policy.py`
  ([source][ref-50])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks`
  `command_surfaces/pipeline_specs.py` ([source][ref-51])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/py36.py`
  ([source][ref-52])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/resource/governance.py` ([source][ref-53])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/artifacts/root`
  `artifacts.py` ([source][ref-54])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks`
  `command_surfaces/command_literals.py` ([source][ref-55])
- `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/delta/policy.py`
  ([source][ref-56])
- [`packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py`][ref-57]
- [`packages/di-effect-tooling/src/di_effect_tooling/format/policy/state.py`][ref-58]
- [`packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py`][ref-59]
- [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/`][ref-60]

### Appendix J: Governance Runbook Sections ([`docs/guides/reference/runbook-registry.md`](runbook-registry.md), 10)

Runbooks are aggregated as section anchors under the canonical
[runbook registry](runbook-registry.md).

- [`docs/guides/reference/runbook-registry.md#environment-setup`][ref-61]
- `docs/guides/reference/runbook-registry.md#runbook-index` (Policy + Quality Gates)
  ([source][ref-62])
- [`docs/guides/reference/runbook-registry.md#tests`](runbook-registry.md#tests)
- `docs/guides/reference/runbook-registry.md#runbook-index` (Architecture + Analysis)
  ([source][ref-63])
- `docs/guides/reference/runbook-registry.md#runbook-index` (Examples + Scenarios)
  ([source][ref-64])
- `docs/guides/reference/runbook-registry.md#runbook-index` (Smoke + Diagnostics) ([source][ref-65])
- [`docs/guides/reference/runbook-registry.md#benchmarks`][ref-66]
- [`docs/guides/reference/runbook-registry.md#maintenance`][ref-67]
- [`docs/guides/reference/runbook-registry-justfile-and-ci.md`][ref-68]
- [`docs/guides/reference/runbook-registry-governance-rollout-closure.md`][ref-69]

### Appendix K: Rules Inventory (`rules`, 30)

- [`rules/agents/agents.md`](../../../rules/agents/agents.md)
- [`rules/agents/autonomy.md`](../../../rules/agents/autonomy.md)
- [`rules/agents/coordination.md`](../../../rules/agents/coordination.md)
- [`rules/guidelines/advanced_topics.md`](../../../rules/guidelines/advanced_topics.md)
- [`rules/guidelines/appendices/artifact_paths.md`][ref-70]
- [`rules/guidelines/appendices/python_portability_matrix.md`][ref-71]
- [`rules/guidelines/appendices/full_decision_matrix_reference.md`][ref-72]
- [`rules/guidelines/appendices/glossary.md`][ref-73]
- [`rules/guidelines/appendices/operational_flags_and_commands.md`][ref-74]
- [`rules/guidelines/appendices/project_example_snippets.md`][ref-75]
- [`rules/guidelines/appendices/README.md`][ref-76]
- [`rules/guidelines/appendices/ssot_reference_map.md`][ref-77]
- [`rules/guidelines/context_rationale.md`][ref-78]
- [`rules/guidelines/decision_lookup.md`](../../../rules/guidelines/decision_lookup.md)
- [`rules/guidelines/implementation_reference.md`][ref-79]
- [`rules/guidelines/metadata.md`](../../../rules/guidelines/metadata.md)
- [`rules/guidelines/quality_assurance.md`][ref-80]
- [`rules/guidelines/quick_reference.md`](../../../rules/guidelines/quick_reference.md)
- [`rules/guidelines/README.md`](../../../rules/guidelines/README.md)
- [`rules/guidelines/scope_boundary.md`](../../../rules/guidelines/scope_boundary.md)
- [`rules/guidelines.md`](../../../rules/guidelines.md)
- [`rules/lint/module_layout.schema.json`][ref-81]
- [`rules/lint/README.md`](../../../rules/lint/README.md)
- [`rules/lint/vale/styles/project/Terms.yml`][ref-82]
- [`rules/lint/vale/styles/project/Weasel.yml`][ref-83]
- [`rules/lint/vale/styles/project_strict/RelativeTime.yml`][ref-84]
- [`rules/lint/vale/styles/project_strict/VagueExecution.yml`][ref-85]
- [`rules/README.md`](../../../rules/README.md)

[ref-1]: ../../../tests/unit/di_effect_cli/test_run_policy.py
[ref-10]: ../../../tests/unit/di_effect_tooling/repo/test_diff_coverage_policy.py
[ref-11]: ../../../tests/unit/di_effect_tooling/test_doc_format_policy.py
[ref-12]: ../../../tests/unit/di_effect_tooling/test_doc_freshness_policy.py
[ref-13]: ../../../tests/unit/di_effect_tooling/test_doc_metrics_policy.py
[ref-14]: ../../../tests/unit/di_effect_tooling/test_doc_naming_policy.py
[ref-15]: ../../../tests/unit/di_effect_tooling/test_doc_registry_policy.py
[ref-16]: ../../../tests/unit/di_effect_tooling/test_doc_size_policy.py
[ref-17]: ../../../tests/unit/di_effect_tooling/test_doc_uniqueness_policy.py
[ref-18]: ../../../tests/unit/di_effect_tooling/repo/test_execution_boundary_policy.py
[ref-19]: ../../../tests/unit/di_effect_tooling/test_lint_gate_policy.py
[ref-2]: ../../../tests/unit/di_effect_core/test_policy.py
[ref-20]: ../../../tests/unit/di_effect_tooling/repo/test_noncanonical_artifact_paths_policy.py
[ref-21]: ../../../tests/unit/di_effect_tooling/repo/test_optional_dependencies_policy.py
[ref-22]: ../../../tests/unit/di_effect_tooling/test_package_metadata.py
[ref-23]: ../../../tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_package_pyproject.py
[ref-24]: ../../../tests/unit/di_effect_tooling/repo/test_pipeline_specs_policy.py
[ref-25]: ../../../tests/unit/di_effect_tooling/test_policy_loader.py
[ref-26]: ../../../tests/unit/di_effect_tooling/repo/test_py36_compat_policy.py
[ref-27]: ../../../tests/unit/di_effect_tooling/repo/resource/test_governance.py
[ref-28]: ../../../tests/unit/di_effect_tooling/repo/test_root_artifacts_policy.py
[ref-29]: ../../../tests/unit/di_effect_tooling/repo/test_command_literals_policy.py
[ref-3]: ../../../tests/unit/di_effect_data/policy/resolution/test_step_resolution.py
[ref-30]: ../../../tests/unit/di_effect_tooling/repo/test_spec_deltas_policy.py
[ref-31]: ../../../tests/unit/di_effect_tooling/repo/opportunity/test_command.py
[ref-32]: ../../../tests/unit/di_effect_tooling/repo/policy/checks/cli/portability/module_boundary/test_contracts.py
[ref-33]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/cli/_framework/policy.py
[ref-34]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/governance/commit_messages.py
[ref-35]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/capability_authority_policy.py
[ref-36]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/config/layout_policy.py
[ref-37]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/diff_coverage.py
[ref-38]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/content/anchors.py
[ref-39]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/content/format.py
[ref-4]: ../../../tests/unit/di_effect_core/test_runtime_cache.py
[ref-40]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/freshness.py
[ref-41]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/metrics.py
[ref-42]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/naming/
[ref-43]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/governance/registry/
[ref-44]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/size.py
[ref-45]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/docs/quality/uniqueness.py
[ref-46]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/execution/_boundary/policy/loading.py
[ref-47]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/artifacts/noncanonical_artifact_paths.py
[ref-48]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/optional_dependencies.py
[ref-49]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/metadata/build/
[ref-5]: ../../../tests/unit/di_effect_tooling/test_artifacts_policy.py
[ref-50]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/layout/policy.py
[ref-51]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/pipeline_specs.py
[ref-52]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability/py36.py
[ref-53]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/resource/governance.py
[ref-54]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/artifacts/root/artifacts.py
[ref-55]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/command_surfaces/command_literals.py
[ref-56]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/delta/policy.py
[ref-57]: ../../../packages/di-effect-tooling/src/di_effect_tooling/artifacts/policy.py
[ref-58]: ../../../packages/di-effect-tooling/src/di_effect_tooling/format/policy/state.py
[ref-59]: ../../../packages/di-effect-tooling/src/di_effect_tooling/lint/gate_policy.py
[ref-6]: ../../../tests/unit/di_effect_tooling/repo/test_cli_framework_policy.py
[ref-60]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/
[ref-61]: runbook-registry.md#environment-setup
[ref-62]: runbook-registry.md#runbook-index
[ref-63]: runbook-registry.md#runbook-index
[ref-64]: runbook-registry.md#runbook-index
[ref-65]: runbook-registry.md#runbook-index
[ref-66]: runbook-registry.md#benchmarks
[ref-67]: runbook-registry.md#maintenance
[ref-68]: runbook-registry-justfile-and-ci.md
[ref-69]: runbook-registry-governance-rollout-closure.md
[ref-7]: ../../../tests/unit/di_effect_tooling/repo/test_commit_message_policy.py
[ref-70]: ../../../rules/guidelines/appendices/artifact_paths.md
[ref-71]: ../../../rules/guidelines/appendices/python_portability_matrix.md
[ref-72]: ../../../rules/guidelines/appendices/full_decision_matrix_reference.md
[ref-73]: ../../../rules/guidelines/appendices/glossary.md
[ref-74]: ../../../rules/guidelines/appendices/operational_flags_and_commands.md
[ref-75]: ../../../rules/guidelines/appendices/project_example_snippets.md
[ref-76]: ../../../rules/guidelines/appendices/README.md
[ref-77]: ../../../rules/guidelines/appendices/ssot_reference_map.md
[ref-78]: ../../../rules/guidelines/context_rationale.md
[ref-79]: ../../../rules/guidelines/implementation_reference.md
[ref-8]: ../../../tests/unit/di_effect_tooling/test_python_portability_authority_policy.py
[ref-80]: ../../../rules/guidelines/quality_assurance.md
[ref-81]: ../../../rules/lint/module_layout.schema.json
[ref-82]: ../../../rules/lint/vale/styles/project/Terms.yml
[ref-83]: ../../../rules/lint/vale/styles/project/Weasel.yml
[ref-84]: ../../../rules/lint/vale/styles/project_strict/RelativeTime.yml
[ref-85]: ../../../rules/lint/vale/styles/project_strict/VagueExecution.yml
[ref-9]: ../../../tests/unit/di_effect_tooling/repo/config/test_layout_policy.py
