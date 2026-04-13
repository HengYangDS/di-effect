# Proposal: Guard canonical JSON rendering in proof-governed Python sources

## Why

The repository treats pretty-formatted JSON as a canonical stored surface. When Python sources pass
`ensure_ascii=False`, generated or refreshed JSON can still pass local generation checks and then be
rewritten by commit hooks, which reintroduces avoidable drift after proof has already succeeded.

That failure mode is not document-specific. It is a proof-baseline gap: source changes can disable
canonical JSON escaping without any pre-commit or policy gate rejecting the change up front.

______________________________________________________________________

## What Changes

- add a tracked JSON-rendering policy for repo Python sources under `packages/` and `scripts/`
- add a changed-only proof gate that fails explicit `ensure_ascii=False` usage in those sources
- normalize the remaining source surfaces that still disable canonical JSON escaping
- wire the new gate into fast pre-commit and policy execution so drift is blocked before commit

Out of scope:

- changing JSON key ordering policy beyond the existing `pretty-format-json` contract
- introducing a new JSON serializer dependency or replacing the repository hook stack

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: change=proof gates MUST fail repo Python sources that explicitly disable canonical JSON escaping so tracked or proof-governed JSON artifacts cannot rely on post-check hook rewrites; facet:lifecycle=validation; facet:surface=cli,schema; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- `.config/tooling/repo/config_layout.toml`
- `.config/tooling/repo/json_rendering.toml`
- `.config/tooling/repo/json_rendering.toml.meta.toml`
- `.pre-commit-config.yaml`
- `.pre-commit-fast.yaml`
- `docs/_generated/governance_mapping.md`
- `docs/_generated/quality_tooling_inventory.md`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/json_rendering_policy.py`
- `scripts/checks/check_doc_freshness.py`
- `scripts/checks/check_json_rendering.py`
- `scripts/run/policy/step_builder.py`
- `scripts/run/policy/step_catalog.py`
- `scripts/run/run_ty.py`
- `tests/unit/di_effect_tooling/test_json_rendering_policy.py`
- `tests/unit/scripts/test_check_config_layout.py`
- `tests/unit/scripts/test_check_json_rendering.py`
- `tests/unit/scripts/test_run_policy_steps_contracts.py`
- `tests/unit/scripts/test_run_policy_steps_scope.py`
- `var/reports/governance/governance-mapping.json`
- `var/reports/governance/governance-mapping.md`
- `var/reports/quality/quality_tooling_inventory.json`
