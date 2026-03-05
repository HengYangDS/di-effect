# Tooling Envs

Developer tooling environment manifests (not runtime `.env` templates).

## Role

- **Role**: Source manifests for local dev tooling.
- **Consumers**: ENV-01 + bootstrap tooling.

---

## Rules

- Tooling env manifests (for example, Conda `environment.yml`) live here.
- Runtime `.env` templates must stay in `.config/env/`.

---

## Files

- Conda base dev env: `.config/tooling/conda/environment.yml` (ENV-01).
- MCP runtime overrides: `.config/tooling/mcp/runtime.toml`.
- Repo layout overrides: `.config/tooling/repo/layout.toml`.
- Section governance policy: `.config/tooling/repo/section_governance.toml`.
- Format selection policy: `.config/tooling/repo/format_selection.toml`.
- Execution boundary policy: `.config/tooling/repo/execution_boundary.toml`.
- Config layout policy: `.config/tooling/repo/config_layout.toml`.
- Commit message policy: `.config/tooling/repo/commit_message.toml`.
- Doc naming policy: `.config/tooling/repo/doc_naming.toml`.
- Root artifacts policy: `.config/tooling/repo/root_artifacts.toml`.
- Spec deltas policy: `.config/tooling/repo/spec_deltas.toml`.
- Resource rules policy: `.config/tooling/repo/resource_rules.toml`.
- Format exception registry: `.config/tooling/repo/format_exceptions.toml`.
- Section governance exception registry: `.config/tooling/repo/section_governance_exceptions.toml`.
- Owner mapping registry: `.config/tooling/repo/owners.toml`.
- Lint/doc gates policy: `.config/tooling/repo/lint_gates.toml`.
- Autonomous learning config (SSOT): `.config/tooling/automation/learning.toml`.
- Optional deps (pydantic split and pydantic2 profiles) are installed after env creation.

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
