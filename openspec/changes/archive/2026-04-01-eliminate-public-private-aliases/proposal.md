# Proposal: Eliminate public/private alias shims

---

## Why

The repository already claims strong SSOT, DRY, and public/private boundary discipline, but a
repo-wide naming anti-pattern still slipped through:

- canonical shared names were implemented as private symbols and then re-exposed with
  `public = _public`
- private modules or helpers were imported as public local names such as
  `from pkg import _helper as helper`
- public modules or helpers were imported as fake-private local names such as
  `from pkg import helper as _helper`
- public names were also rebound from private module handles such as `symbol = _module.symbol`
- public names were rebound from private names with non-matching spellings such as
  `exported = _impl`
- private local names were rebound from public names such as `_scan_roots = SCAN_ROOTS`

That structure is not harmless style noise. It creates two names for one semantic role, weakens
grepability and review clarity, and lies about boundary intent. If a symbol is canonical enough to
be shared under a public name, the definition site should carry that canonical name directly.

This cleanup is intentionally local-first. The repository should fail these violations inside task
worktrees, pre-commit, and policy execution before any remote PR workflow becomes relevant.

---

## What Changes

In scope:

- remove repo-wide same-name `public = _public` shims from governed Python sources
- remove equivalent top-level import-alias variants that disguise `_private` names as public local
  names or disguise public names as fake-private local names
- remove equivalent top-level assignment-alias variants that disguise `_private` names as public
  local names or disguise public names as fake-private local names
- remove top-level `public = _private_module.public_symbol` export aliases from governed Python
  sources
- remove high-churn private local shims rebound from public namespace attributes in policy
  orchestration modules when the underscore spelling is not semantically private
- rename canonical shared helpers so their definition sites use the real public names directly
- keep compat façades compliant with dependency-hygiene policy by using explicit dynamic export
  loading instead of static third-party import aliases
- keep bounded compatibility handling explicit where needed instead of using silent alias shells
- add one AST-backed proof gate for these patterns and wire it into repo-local policy and pre-commit
  execution
- add targeted regression coverage and an OpenSpec delta for the new invariant

Out of scope:

- eliminating every cross-module private access pattern in the repository
- renaming intentionally private symbols that remain private and are not disguised as public
- introducing remote-only governance or vendor-specific lint backends as the enforcement authority

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=repo-local proof gates MUST fail Python sources that disguise private
  implementations through top-level public/private assignment shims, public aliases of private
  imports, private local aliases of public imports, private local aliases of public-root attributes,
  or public aliases of private module-handle attributes, while keeping dunder-module imports out of
  scope for this rule; facet:lifecycle=validation; facet:surface=cli,schema;
  facet:consumer=human,agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - [`packages/di-effect-cli/src/di_effect_cli/control_plane/__main__.py`][ref-1]
  - \[`packages/removed runtime package/src/removed_runtime_namespace`\][ref-2]
  - \[`packages/removed runtime package/src/removed_runtime_namespace`\][ref-3]
  - \[`packages/removed runtime package/src/removed_runtime_namespace/packaging`\][ref-4]
  - \[`packages/removed runtime package/src/removed_runtime_namespace`\][ref-5]
  - \[`packages/di-effect-core/src/di_effect_core/optional/pydantic.py`\][ref-6]
  - \[`packages/removed runtime package/src/removed_runtime_namespace`\][ref-7]
  - \[`packages/di-effect-core/src/di_effect_core/graph/core.py`\][ref-8]
  - \[`packages/di-effect-core/src/di_effect_core/graph/core.py`\][ref-9]
  - [`packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py`][ref-10]
  - [`packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py`][ref-11]
  - `packages/di-effect-data/src/di_effect_data/pipeline/spec/normalization.py` ([source][ref-12])
  - `packages/di-effect-tooling/src/di_effect_tooling/cli/reporting/checks/report.py`
    ([source][ref-13])
  - [`packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/paths.py`][ref-14]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity` `collaboration_hardening.py`
    ([source][ref-15])
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime`][ref-16]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/compat`
    `public_private_alias_boundary.py` ([source][ref-17])
  - [`init.py`][ref-18]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/completions.py`
    ([source][ref-19])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/refactor/scan`
    `telemetry/ssot.py` ([source][ref-20])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/refactor/scan`
    `telemetry/structural.py` ([source][ref-21])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance`
    `autonomy/evolve.py` ([source][ref-22])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor`
    `scan/command.py` ([source][ref-23])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py`
    ([source][ref-24])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules` `__main__.py`
    ([source][ref-25])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli` `generate.py`
    ([source][ref-26])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill` `sync.py`
    ([source][ref-27])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker` `shadow/host.py`
    ([source][ref-28])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/container.py` ([source][ref-29])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/shared.py` ([source][ref-30])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker`
    `shadow/workspace/materialize.py` ([source][ref-31])
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog` `step_builder.py`
    ([source][ref-32])
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog`][ref-33]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog`][ref-34]
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime`
    `work_tracking_commands.py` ([source][ref-35])
  - [`packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/cli/run.py`][ref-36]
  - [`packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy.py`][ref-37]
  - [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][ref-38]
  - [`.pre-commit-config.yaml`](../../../../.pre-commit-config.yaml)
  - [`.pre-commit-fast.yaml`](../../../../.pre-commit-fast.yaml)
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/compat`
    `public_private_alias_boundary/test_aliases.py` ([source][ref-39])
  - [`tests/unit/di_effect_cli/test_run_policy.py`][ref-40]
  - [`tests/unit/di_effect_core/injector/test_asyncio.py`][ref-41]
  - [`tests/unit/di_effect_tooling/tests/matrix`][ref-42]
  - [`tests/unit/di_effect_tooling/repo/commands/maintenance/autonomy/`][ref-43]
  - [`tests/unit/di_effect_tooling/repo/opportunity/`][ref-44]
  - `tests/unit/di_effect_tooling/repo/quality_tool_inventory/cli/test_generate.py`
    ([source][ref-45])
  - `tests/unit/di_effect_tooling/repo/temporal_runtime/worker/runtime` `test_workflows.py`
    ([source][ref-46])
  - [`tests/unit/di_effect_tooling/repo/temporal_runtime/schedules/`][ref-47]
  - [`tests/unit/di_effect_tooling/repo/autonomy/runtime/docker/shadow/`][ref-48]
  - [`tests/unit/di_effect_tooling/repo/policy/`][ref-49]
  - [`tests/unit/di_effect_tooling/repo/policy/`][ref-50]
  - [`tests/unit/di_effect_tooling/repo/policy/`][ref-51]
  - [`tests/unit/di_effect_tooling/repo/policy/catalog/slices/test_docs.py`][ref-52]
  - `tests/unit/di_effect_tooling/repo/policy/catalog/step_builder/test_python.py`
    ([source][ref-53])
  - [`tests/unit/di_effect_tooling/repo/work_tracking/workflow/test_steps.py`][ref-54]
  - [`openspec/specs/proof-baseline/spec.md`](../../../specs/proof-baseline/spec.md)

- Interfaces, migrations, or operational risks:

  - no remote lifecycle or public product interface change is intended
  - compatibility surfaces that must preserve historical spellings should use explicit compatibility
    routing, not `public = _private` shells

[ref-1]: ../../../../packages/di-effect-cli/src/di_effect_cli/control_plane/__main__.py
[ref-10]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/asyncio.py
[ref-11]: ../../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py
[ref-12]: ../../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/normalization.py
[ref-13]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/cli/reporting/checks/report.py
[ref-14]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/paths.py
[ref-15]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/collaboration_hardening.py
[ref-16]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime
[ref-17]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/public_private_alias_boundary.py
[ref-18]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/package/cli/boundaries/init.py
[ref-19]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/cli/completions.py
[ref-2]: ../../../../packages/removed%20runtime%20package/src/removed_runtime_namespace
[ref-20]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/refactor/scan/telemetry/ssot.py
[ref-21]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/refactor/scan/telemetry/structural.py
[ref-22]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/commands/maintenance/autonomy/evolve.py
[ref-23]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/refactor/scan/command.py
[ref-24]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/__main__.py
[ref-25]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/schedules/__main__.py
[ref-26]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory/cli/generate.py
[ref-27]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py
[ref-28]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/host.py
[ref-29]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/container.py
[ref-3]: ../../../../packages/removed%20runtime%20package/src/removed_runtime_namespace
[ref-30]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/shared.py
[ref-31]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/docker/shadow/workspace/materialize.py
[ref-32]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog/step_builder/
[ref-33]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog
[ref-34]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog
[ref-35]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/model/constants.py
[ref-36]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/cli/run.py
[ref-37]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/python/cli/mypy/
[ref-38]: ../../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
[ref-39]: ../../../../tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/policy/public_private_alias_boundary/test_aliases.py
[ref-4]: ../../../../packages/removed%20runtime%20package/src/removed_runtime_namespace/packaging
[ref-40]: ../../../../tests/unit/di_effect_cli/test_run_policy.py
[ref-41]: ../../../../tests/unit/di_effect_core/injector/test_asyncio.py
[ref-42]: ../../../../tests/unit/di_effect_tooling/tests/matrix
[ref-43]: ../../../../tests/unit/di_effect_tooling/repo/commands/maintenance/autonomy/
[ref-44]: ../../../../tests/unit/di_effect_tooling/repo/opportunity/
[ref-45]: ../../../../tests/unit/di_effect_tooling/repo/quality_tool_inventory/cli/test_generate.py
[ref-46]: ../../../../tests/unit/di_effect_tooling/repo/temporal_runtime/worker/runtime/test_workflows.py
[ref-47]: ../../../../tests/unit/di_effect_tooling/repo/temporal_runtime/schedules/
[ref-48]: ../../../../tests/unit/di_effect_tooling/repo/autonomy/runtime/docker/shadow/
[ref-49]: ../../../../tests/unit/di_effect_tooling/repo/policy/
[ref-5]: ../../../../packages/removed%20runtime%20package/src/removed_runtime_namespace
[ref-50]: ../../../../tests/unit/di_effect_tooling/repo/policy/
[ref-51]: ../../../../tests/unit/di_effect_tooling/repo/policy/
[ref-52]: ../../../../tests/unit/di_effect_tooling/repo/policy/catalog/slices/test_docs.py
[ref-53]: ../../../../tests/unit/di_effect_tooling/repo/policy/catalog/step_builder/test_python.py
[ref-54]: ../../../../tests/unit/di_effect_tooling/repo/work_tracking/workflow/test_steps.py
[ref-6]: ../../../../packages/di-effect-core/src/di_effect_core/optional/pydantic.py
[ref-7]: ../../../../packages/removed%20runtime%20package/src/removed_runtime_namespace
[ref-8]: ../../../../packages/di-effect-core/src/di_effect_core/graph/core.py
[ref-9]: ../../../../packages/di-effect-core/src/di_effect_core/graph/core.py
