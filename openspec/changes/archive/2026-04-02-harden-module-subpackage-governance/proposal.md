# Proposal: Harden Module Subpackage Governance

______________________________________________________________________

## Why

The repository currently carries two conflicting structural stories for split Python concepts. The
package-init boundary policy already enforces boundary-only `__init__.py` files with no same-package
imports or symbol re-exports, but the guideline still describes a second dialect where one concept
may stay spread across sibling prefix files in the same directory.

That conflict produces the exact failure mode now visible in families such as `repo_ontology*`:
concept names leak into filenames, imports become harder to reason about, package boundaries stop
being uniform, and file paths become longer instead of more coherent. The repository needs one rule,
not a growing patch stack.

______________________________________________________________________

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

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: change=governed multi-file library concepts must own one subpackage
  namespace with boundary-only package roots; facet:python-surface=library,facet:namespace=module
- `proof-baseline`: change=module-layout proof lanes expand touched namespace families and fail
  sibling prefix-family library layouts during targeted scans; facet:proof-lane=module-layout

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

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
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity_learning_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_taxonomy.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_workspace_consistency.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/module_layout/namespace_families.py`
  - `.config/ci/test-impact-map.toml`
  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `.config/ci/README.md`
  - `docs/guides/reference/runbook-registry-justfile-and-ci.md`
  - `scripts/checks/check_module_layout.py`
  - `scripts/checks/check_governance_kernel_bootstrap.py`
  - `scripts/checks/check_openspec_change_completeness.py`
  - `scripts/checks/check_principle_coverage.py`
  - `scripts/checks/check_principle_registry.py`
  - `scripts/checks/check_branch_promotion_policy.py`
  - `scripts/checks/check_gitlab_branch_governance_contract.py`
  - `scripts/checks/check_tool_stack_drift.py`
  - `scripts/checks/check_spec_deltas.py`
  - `scripts/checks/check_section_governance.py`
  - `scripts/generate/generate_governance_mapping.py`
  - `scripts/generate/generate_quality_tool_inventory.py`
  - `scripts/maintenance/discover_skill_opportunities.py`
  - `scripts/maintenance/harden_collaboration.py`
  - `scripts/maintenance/skill_opportunity_runtime.py`
  - `scripts/run/policy/change_flags.py`
  - `scripts/run/run_changed_tests.py`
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
  - `tests/unit/di_effect_tooling/test_openspec_change_routing.py`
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
  - `tests/unit/scripts/test_check_module_layout.py`
  - `tests/unit/scripts/test_check_spec_deltas.py`
  - `tests/unit/scripts/test_check_section_governance.py`
  - `tests/unit/scripts/test_generate_governance_mapping.py`
  - `tests/unit/scripts/test_generate_quality_tool_inventory.py`
  - `tests/unit/scripts/test_harden_collaboration.py`
  - `tests/unit/scripts/test_hook_steps.py`
  - `tests/unit/scripts/test_run_policy_change_flags.py`
  - `tests/unit/scripts/test_run_changed_tests.py`
  - [rules/guidelines/context_rationale.md](../../../../rules/guidelines/context_rationale.md)
  - `openspec/specs/package-isolation/spec.md`
  - `openspec/specs/proof-baseline/spec.md`

- Interfaces, migrations, or operational risks:

  - `repo_ontology` now resolves as a true subpackage with callers importing concrete submodules
    such as `di_effect_tooling.repo.repo_ontology.api`.
  - `section_governance` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.section_governance.policy`.
  - `quality_tool_inventory` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.quality_tool_inventory.sources`.
  - `skill_discovery` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.skill_discovery.health`.
  - `openspec_changed` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.openspec_changed.surface_aggregate`.
  - `openspec_spec` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.openspec_spec.validation`.
  - `openspec_change` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.openspec_change.surface_aggregate`.
  - `governance_kernel` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.governance_kernel.api`,
    `di_effect_tooling.repo.governance_kernel.registry`, and
    `di_effect_tooling.repo.governance_kernel.support`.
  - `tool_stack` now resolves as a true subpackage with callers importing concrete submodules such
    as `di_effect_tooling.repo.tool_stack.defaults`,
    `di_effect_tooling.repo.tool_stack.compose_metadata`,
    `di_effect_tooling.repo.tool_stack.registry`, and
    `di_effect_tooling.repo.tool_stack.runtime_surface`.
  - `branch_promotion` now resolves as a true subpackage with callers importing concrete
    submodules such as `di_effect_tooling.repo.branch_promotion.policy` and
    `di_effect_tooling.repo.branch_promotion.evaluator`.
  - Shared git-hook helpers now resolve from the owned `_hook/` namespace with concrete imports
    such as `_hook.env`, `_hook.steps`, `_hook.perf`, and `_hook.repo_loaders`.
  - Hook-local pre-commit and pre-push support now resolve from owned `_pre_commit/` and
    `_pre_push/` namespaces with concrete imports such as `_pre_commit.flow`,
    `_pre_commit.process`, `_pre_push.flow`, and `_pre_push.execution`.
  - Historical prefix-family debt outside the touched scope remains as migration debt, but the
    proof ratchet now activates as soon as one file from a governed family is touched.
