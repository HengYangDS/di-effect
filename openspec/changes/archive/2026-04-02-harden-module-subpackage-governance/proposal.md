# Proposal: Harden Module Subpackage Governance

---

## Why

The repository carries two conflicting structural stories for split Python concepts. The
package-init boundary policy already enforces boundary-only `__init__.py` files with no same-package
imports or symbol re-exports, but the guideline still describes a second dialect where one concept
may stay spread across sibling prefix files in the same directory.

That conflict produces the exact failure mode now visible in families such as `repo_ontology*`:
concept names leak into filenames, imports become harder to reason about, package boundaries stop
being uniform, and file paths become longer instead of more coherent. The repository needs one rule,
not a growing patch stack.

---

## What Changes

In scope:

- Replace the old same-package split dialect with one namespace-ownership rule for governed
  multi-file library concepts.
- Harden `check_module_layout` so targeted library scans expand touched namespace families and fail
  sibling prefix-family layouts.
- Convert `repo_ontology`, `section_governance`, `quality_tool_inventory`, `skill_discovery`,
  `openspec_changed`, `openspec_spec`, `openspec_change`, `governance_kernel`, `tool_stack`,
  `branch_promotion`, and shared git-hook `_hook`, `_pre_commit`, and `_pre_push` helpers into
  owned-subpackage shapes as reference migrations.
- Align guideline text, live specs, and active change artifacts with the same rule.

Out of scope:

- Repo-wide migration of every historical prefix-family module group in one change.
- Test naming conventions and non-library naming patterns.
- Introducing package-root compatibility re-export shims to preserve pre-migration import paths.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: change=governed multi-file library concepts must own one subpackage namespace
  with boundary-only package roots; facet:python-surface=library,facet:namespace=module
- `proof-baseline`: change=module-layout proof lanes expand touched namespace families and fail
  sibling prefix-family library layouts during targeted scans; facet:proof-lane=module-layout

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/repo_ontology/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/skill_discovery/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_changed/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/print_tool_stack_default.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tools/stacks.py`
  - `.githooks/_hook/`
  - `.githooks/_pre_commit/`
  - `.githooks/_pre_push/`
  - `.githooks/pre-commit`
  - `.githooks/pre-push`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity_learning_runtime.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/sources/taxonomy.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/surface/workspace_consistency.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/namespace_families.py
    ```

  - `.config/ci/test-impact-map.toml`
  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `.config/ci/README.md`
  - `docs/guides/reference/runbook-registry-justfile-and-ci.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/module_layout.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/checks/kernel_bootstrap.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/change_completeness.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/checks/principle_coverage.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/checks/principle_registry.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/promotion_policy.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/gitlab_governance.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/tool_stack_drift.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/spec_deltas.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/section_governance/cli/sections.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel/reporting/cli/registry/mapping.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/generate.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/collaboration/hardening.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/scope/change_flags.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/changed/cli/run.py`
  - `tests/unit/di_effect_tooling/test_module_layout_namespace_families.py`
  - `tests/unit/di_effect_tooling/governance_kernel/test_api.py`
  - `tests/unit/di_effect_tooling/tool_stack/test_compose_metadata.py`
  - `tests/unit/di_effect_tooling/tool_stack/test_defaults.py`
  - `tests/unit/di_effect_tooling/tool_stack/test_registry.py`
  - `tests/unit/di_effect_tooling/tool_stack/test_runtime_surface.py`
  - `tests/unit/di_effect_tooling/branch_promotion/test_evaluator.py`
  - `tests/unit/di_effect_tooling/branch_promotion/test_policy.py`
  - `tests/unit/di_effect_tooling/test_openspec_change_aggregate.py`
  - `tests/unit/di_effect_tooling/test_openspec_change_audit.py`
  - `tests/unit/di_effect_tooling/test_openspec_change_contract.py`
  - `tests/unit/di_effect_tooling/repo/openspec_change/routing/test_routing.py`
  - `tests/unit/di_effect_tooling/test_openspec_change_routing_surface.py`
  - `tests/unit/di_effect_tooling/test_openspec_change_surface.py`
  - `tests/unit/di_effect_tooling/test_openspec_change_surface_aggregate.py`
  - `tests/unit/di_effect_tooling/test_openspec_changed_change_aggregate.py`
  - `tests/unit/di_effect_tooling/test_openspec_changed_routing_surface_aggregate.py`
  - `tests/unit/di_effect_tooling/test_openspec_changed_spec_aggregate.py`
  - `tests/unit/di_effect_tooling/test_openspec_changed_surface_aggregate.py`
  - `tests/unit/di_effect_tooling/test_openspec_spec_delta_audit.py`
  - `tests/unit/di_effect_tooling/test_openspec_spec_path_audit.py`
  - `tests/unit/di_effect_tooling/test_openspec_spec_validation.py`
  - `tests/unit/di_effect_tooling/test_quality_tool_inventory_markdown.py`
  - `tests/unit/di_effect_tooling/test_skill_discovery_helpers.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/layout/test_module_layout.py`
  - `tests/unit/di_effect_tooling/repo/openspec_spec/cli/test_openspec_commands.py`
  - `tests/unit/di_effect_tooling/repo/section_governance/cli/test_sections.py`
  - `tests/unit/di_effect_tooling/repo/governance_kernel/reporting/cli/test_mapping.py`
  - `tests/unit/di_effect_tooling/repo/quality_tool_inventory/cli/test_generate.py`
  - `tests/unit/di_effect_tooling/repo/opportunity/cli/test_collaboration_hardening.py`
  - `tests/unit/di_effect_tooling/repo/test_githooks_command_plane.py`
  - `tests/unit/di_effect_tooling/repo/policy/`
  - `tests/unit/di_effect_tooling/tests/changed/entrypoints/test_command_kernel.py`
  - [rules/guidelines/context_rationale.md][ref-1]
  - `openspec/specs/package-isolation/spec.md`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - `repo_ontology` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.repo_ontology.api`.
  - `section_governance` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.section_governance.policy`.
  - `quality_tool_inventory` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.quality_tool_inventory.sources`.
  - `skill_discovery` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.skill_discovery.health`.
  - `openspec_changed` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.openspec_changed.surface_aggregate`.
  - `openspec_spec` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.openspec_spec.validation.validation`.
  - `openspec_change` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.openspec_change.surface_aggregate`.
  - `governance_kernel` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.governance_kernel.api`,
    `di_effect_tooling.repo.governance_kernel.registry`, and
    `di_effect_tooling.repo.governance_kernel.support`.
  - `tool_stack` now resolves as a true subpackage with callers importing concrete submodules such
    as `di_effect_tooling.repo.tool_stack.defaults`,
    `di_effect_tooling.repo.tool_stack.compose_metadata`,
    `di_effect_tooling.repo.tool_stack.registry`, and
    `di_effect_tooling.repo.tool_stack.runtime_surface`.
  - `branch_promotion` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.branch_promotion.policy` and
    `di_effect_tooling.repo.branch_promotion.evaluator`.
  - Shared git-hook helpers now resolve from the owned `_hook/` namespace with concrete imports such
    as `_hook.env`, `_hook.planning.steps`, `_hook.perf`, and `_hook.repo.loaders`.
  - Hook-local pre-commit and pre-push support now resolve from owned `_pre_commit/` and
    `_pre_push/` namespaces with concrete imports such as `_pre_commit.flow`, `_pre_commit.process`,
    `_pre_push.flow`, and `_pre_push.execution`.
  - Historical prefix-family debt outside the touched scope remains as migration debt, but the proof
    ratchet now activates once one file from a governed family is touched.

[ref-1]: ../../../../rules/guidelines/context_rationale.md
