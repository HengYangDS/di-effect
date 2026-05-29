# Tooling Envs

Developer tooling environment contracts and related manifests (not runtime `.env` templates).

---

## Role

- **Role**: Source manifests for local dev tooling.
- **Consumers**: [ENV-01](../../docs/guides/reference/runbook-registry.md#environment-setup)

  - bootstrap tooling.

---

## Rules

- Tooling contracts live here; the canonical host-env manifest is [`pixi.toml`](../../pixi.toml) and
  the tracked lock is [`pixi.lock`](../../pixi.lock).
- Runtime `.env` templates must stay in [`.config/env/`](../env/README.md).

---

## Files

- Host-env authority contract: [`.config/tooling/repo/host_env.toml`](repo/host_env.toml)
  ([ENV-01](../../docs/guides/reference/runbook-registry.md#environment-setup)).
- Pixi host-env manifest: [`pixi.toml`](../../pixi.toml)
  ([ENV-01](../../docs/guides/reference/runbook-registry.md#environment-setup)).
- Pixi host-env lock: [`pixi.lock`](../../pixi.lock)
  ([ENV-01](../../docs/guides/reference/runbook-registry.md#environment-setup)).
- Locked baseline dependency sync is explicit through
  [ENV-01](../../docs/guides/reference/runbook-registry.md#environment-setup) or
  [ENV-03](../../docs/guides/reference/runbook-registry.md#environment-setup), not via inline
  `pip -r` side effects inside environment manifests.
- MCP runtime overrides: [`.config/tooling/mcp/runtime.toml`](mcp/runtime.toml).
- Repo layout overrides: [`.config/tooling/repo/layout.toml`](repo/layout.toml).
- Section governance policy:
  [`.config/tooling/repo/section_governance.toml`](repo/section_governance.toml).
- Format selection policy:
  [`.config/tooling/repo/format_selection.toml`](repo/format_selection.toml).
- Execution boundary policy:
  [`.config/tooling/repo/execution_boundary.toml`](repo/execution_boundary.toml).
- Config layout policy: [`.config/tooling/repo/config_layout.toml`](repo/config_layout.toml).
- Commit message policy: [`.config/tooling/repo/commit_message.toml`](repo/commit_message.toml).
- Doc naming policy: [`.config/tooling/repo/doc_naming.toml`](repo/doc_naming.toml).
- Root artifacts policy: [`.config/tooling/repo/root_artifacts.toml`](repo/root_artifacts.toml).
- Spec deltas policy: [`.config/tooling/repo/spec_deltas.toml`](repo/spec_deltas.toml).
- Resource rules policy: [`.config/tooling/repo/resource_rules.toml`](repo/resource_rules.toml).
- Command literals policy:
  [`.config/tooling/repo/command_literals.toml`](repo/command_literals.toml).
- CLI framework policy: [`.config/tooling/repo/cli_framework.toml`](repo/cli_framework.toml).
- Diff coverage policy: [`.config/tooling/repo/diff_coverage.toml`](repo/diff_coverage.toml).
- Doc format policy: [`.config/tooling/repo/doc_format.toml`](repo/doc_format.toml).
- Python portability authority policy:
  [`.config/tooling/repo/python_portability_authority.toml`][policy-python-portability-authority].
- Doc registry policy: [`.config/tooling/repo/doc_registry.toml`](repo/doc_registry.toml).
- Optional dependencies policy:
  [`.config/tooling/repo/optional_dependencies.toml`](repo/optional_dependencies.toml).
- Artifacts policy: [`.config/tooling/repo/artifacts.toml`](repo/artifacts.toml).
- Doc freshness policy: [`.config/tooling/repo/doc_freshness.toml`](repo/doc_freshness.toml).
- Pipeline specs policy: [`.config/tooling/repo/pipeline_specs.toml`](repo/pipeline_specs.toml).
- Doc size policy: [`.config/tooling/repo/doc_size.toml`](repo/doc_size.toml).
- Doc metrics policy: [`.config/tooling/repo/doc_metrics.toml`](repo/doc_metrics.toml).
- Doc uniqueness policy: [`.config/tooling/repo/doc_uniqueness.toml`](repo/doc_uniqueness.toml).
- Doc anchors policy: [`.config/tooling/repo/doc_anchors.toml`](repo/doc_anchors.toml).
- Doc native markdown policy:
  [`.config/tooling/repo/doc_native_markdown.toml`](repo/doc_native_markdown.toml).
- Package build targets policy:
  [`.config/tooling/repo/package_build_targets.toml`](repo/package_build_targets.toml).
- Package data layout policy:
  [`.config/tooling/repo/package_data_layout.toml`](repo/package_data_layout.toml).
- Package metadata policy:
  [`.config/tooling/repo/package_metadata.toml`](repo/package_metadata.toml).
- Noncanonical artifact paths policy:
  [`.config/tooling/repo/noncanonical_artifact_paths.toml`][policy-noncanonical-artifact-paths].
- Governance reporting policy:
  [`.config/tooling/repo/governance_reporting.toml`](repo/governance_reporting.toml).
- Python 3.12 epoch policy:
  [`.config/tooling/repo/python_portability_authority.toml`][policy-python-portability-authority].
- Optional format exception registry: `.config/tooling/repo/format_exceptions.toml` (create only
  when [`.config/tooling/repo/format_selection.toml`](repo/format_selection.toml) adds explicit
  `txt` file exceptions).
- Optional section governance exception registry:
  `.config/tooling/repo/section_governance_exceptions.toml` (create only for temporary, expiring
  waivers; missing by default means zero waivers).
- Owner mapping registry: [`.config/tooling/repo/owners.toml`](repo/owners.toml).
- Lint/doc gates policy: [`.config/tooling/repo/lint_gates.toml`](repo/lint_gates.toml).
- Autonomous learning config (SSOT):
  [`.config/tooling/automation/learning.toml`](automation/learning.toml).
- Optional deps (pydantic base and profiles) are installed after env creation.

---

## Policy Overrides

- `DI_EFFECT_FORMAT_SELECTION_POLICY_PATH` overrides format selection policy path.
- `DI_EFFECT_LINT_GATES_POLICY_PATH` overrides lint/doc gates policy path.
- `DI_EFFECT_EXECUTION_BOUNDARY_POLICY_PATH` overrides execution-boundary policy path.
- `DI_EFFECT_CONFIG_LAYOUT_POLICY_PATH` overrides config-layout policy path.
- `DI_EFFECT_COMMIT_MESSAGE_POLICY_PATH` overrides commit-message policy path.
- `DI_EFFECT_DOC_NAMING_POLICY_PATH` overrides doc-naming policy path.
- `DI_EFFECT_ROOT_ARTIFACTS_POLICY_PATH` overrides root-artifacts policy path.
- `DI_EFFECT_SPEC_DELTAS_POLICY_PATH` overrides spec-deltas policy path.
- `DI_EFFECT_RESOURCE_RULES_POLICY_PATH` overrides resource-rules policy path.
- `DI_EFFECT_COMMAND_LITERALS_POLICY_PATH` overrides command-literals policy path.
- `DI_EFFECT_CLI_FRAMEWORK_POLICY_PATH` overrides cli-framework policy path.
- `DI_EFFECT_DIFF_COVERAGE_POLICY_PATH` overrides diff-coverage policy path.
- `DI_EFFECT_DOC_FORMAT_POLICY_PATH` overrides doc-format policy path.
- `DI_EFFECT_PYTHON_PORTABILITY_AUTHORITY_POLICY_PATH` overrides python-portability-authority policy
  path.
- `DI_EFFECT_DOC_REGISTRY_POLICY_PATH` overrides doc-registry policy path.
- `DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH` overrides optional-dependencies policy path.
- `DI_EFFECT_ARTIFACT_POLICY_PATH` overrides artifacts policy path.
- `DI_EFFECT_DOC_FRESHNESS_POLICY_PATH` overrides doc-freshness policy path.
- `DI_EFFECT_PIPELINE_SPECS_POLICY_PATH` overrides pipeline-specs policy path.
- `DI_EFFECT_DOC_SIZE_POLICY_PATH` overrides doc-size policy path.
- `DI_EFFECT_DOC_METRICS_POLICY_PATH` overrides doc-metrics policy path.
- `DI_EFFECT_DOC_UNIQUENESS_POLICY_PATH` overrides doc-uniqueness policy path.
- `DI_EFFECT_DOC_ANCHORS_POLICY_PATH` overrides doc-anchors policy path.
- `DI_EFFECT_DOC_NATIVE_MARKDOWN_POLICY_PATH` overrides doc-native-markdown policy path.
- `DI_EFFECT_PACKAGE_BUILD_TARGETS_POLICY_PATH` overrides package-build-targets policy path.
- `DI_EFFECT_PACKAGE_DATA_LAYOUT_POLICY_PATH` overrides package-data-layout policy path.
- `DI_EFFECT_PACKAGE_METADATA_POLICY_PATH` overrides package-metadata policy path.
- `DI_EFFECT_NONCANONICAL_ARTIFACT_PATHS_POLICY_PATH` overrides noncanonical artifact paths policy
  path.
- `DI_EFFECT_GOVERNANCE_REPORTING_POLICY_PATH` overrides governance-reporting policy path.

[policy-noncanonical-artifact-paths]: repo/noncanonical_artifact_paths.toml
[policy-python-portability-authority]: repo/python_portability_authority.toml
