# Proposal: Harden governance principles and backend coverage reporting

## Why

The repository now carries a compiled principle registry and vocabulary registry under repo-meta
truth, and the governance kernel, quality inventory, and universal gate consume that data. Before
this change, those surfaces had two gaps:

- proof and reporting surfaces did not expose principle selection as a first-class part of
  governance planning; and
- mature-tool backend adoption for principles could only look "missing" even when the repository
  carried a tracked central exception during staged rollout.

That mismatch made the canonical governance truth stronger than the proof and report surfaces that
operators actually review.

______________________________________________________________________

## What Changes

- publish compiled principle and vocabulary registries as tracked repo-meta governance inputs
- add principle registry and principle coverage proof sets to the tracked kernel registry snapshot
  and policy
  inventory
- classify principle-declared backends as `active`, `adapted`, `excepted`, or `missing` using
  canonical backend IDs and the central exception registry
- extend universal-gate plan, telemetry, and summary reports with selected principles and
  principle counts
- retire the temporary module-layout baseline for principle-governance reporting by splitting
  oversized governance-kernel and quality-inventory helpers into package-owned modules while
  preserving stable import wrappers

Out of scope:

- adopting `deptry`, `jscpd`, or `semgrep` in this change
- changing repo-wide governance score thresholds or promotion policy

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: change=repo-meta truth MUST own compiled principle and vocabulary
  registries for non-doc governance semantics while downstream reports remain derived;
  facet:lifecycle=design,validation; facet:surface=config,repo-meta; facet:consumer=human,agent;
  facet:authority=repo-local
- `proof-baseline`: change=quality inventory proof MUST publish principle registry and coverage
  entrypoints and MUST classify principle backend evidence through active, adapted, excepted, and
  missing states using the central exception registry; facet:lifecycle=commit,validation;
  facet:surface=cli,inventory; facet:consumer=human,agent; facet:authority=repo-local
- `proof-lane-execution`: change=universal-gate planning and derived reports MUST surface selected
  principles and principle counts alongside claims and proof sets; facet:lifecycle=runtime,validation;
  facet:surface=cli,telemetry; facet:consumer=human,agent; facet:authority=repo-local

______________________________________________________________________

## Impact

- `.config/tooling/repo/meta/README.md`
- `.config/tooling/repo/meta/principles.toml`
- `.config/tooling/repo/meta/vocabulary.toml`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel_coverage.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel_graph.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel_registry.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/governance_kernel_support.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_principles.py`
- `packages/di-effect-tooling/src/di_effect_tooling/repo/quality_tool_inventory_sources.py`
- `scripts/checks/check_principle_registry.py`
- `scripts/checks/check_principle_coverage.py`
- `scripts/checks/check_quality_tooling_inventory.py`
- `scripts/generate/generate_quality_tool_inventory.py`
- `scripts/maintenance/generate_governance_scorecard.py`
- `scripts/maintenance/generate_universal_gate_report.py`
- `scripts/run/policy/step_catalog.py`
- `scripts/run/run_universal_gate.py`
- `system/exceptions.toml`
- `system/kernel.schema.json`
- `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`
- `tests/unit/di_effect_tooling/test_governance_kernel.py`
- `tests/unit/scripts/test_check_principle_coverage.py`
- `tests/unit/scripts/test_check_principle_registry.py`
- `tests/unit/scripts/test_check_quality_tooling_inventory.py`
- `tests/unit/scripts/test_generate_governance_scorecard.py`
- `tests/unit/di_effect_tooling/test_quality_tool_inventory_markdown.py`
- `tests/unit/scripts/test_generate_quality_tool_inventory.py`
- `tests/unit/scripts/test_generate_universal_gate_report.py`
- `tests/unit/scripts/test_run_universal_gate.py`
