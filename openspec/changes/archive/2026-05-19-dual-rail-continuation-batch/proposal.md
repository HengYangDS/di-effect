# Proposal: Dual Rail Continuation Batch

---

## Why

The global execution capsule now lands governance and capability slices, but the next continuation
step still points at a broad extraction corpus docs queue. Agents need a smaller machine-readable
absorption batch, governance mutation gates need compact audit summaries, and quant/data-platform
profiles need one more current-LTS proof that dataset, feature, and backtest workcells stay local
proof/evidence closures rather than target backend execution.

---

## What Changes

In scope:

- Add scoped extraction corpus resolution filters so broad path-prefix decisions can be limited by
  classification, top-level, and OpenSpec requirement state.
- Close the current `docs/no-openspec` extraction corpus fact slice through tracked resolution entries
  without mutating or deleting the archived extraction evidence worktree.
- Surface an absorption batch in extraction corpus slices and the global execution capsule.
- Add compact mutation gate summaries with ready/blocked gate ids, evidence refs, and blocker refs.
- Add a current-LTS quant research workcell profile preset and local apply proof.

Out of scope:

- Deleting the archived extraction evidence worktree.
- Provider execution, target data-engine execution, scheduler execution, model registry support, or
  Python 3.12-only backend activation.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=execution-capsule; reuse=extend; change=extraction corpus slices and
  capsule next actions expose bounded absorption batch refs; facet:lifecycle=coordination
- `kernel`: subject=mutation-preflight; reuse=extend; change=mutation readiness payloads include
  compact gate summaries for audit and repair; facet:lifecycle=validation
- `data-platform`: subject=quant-research-workcell-profile; reuse=extend; change=current-LTS quant
  dataset/feature/backtest profiles lower through local proof/evidence workcells without target
  backend execution; facet:lifecycle=runtime

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/extraction_resolutions.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/extraction corpus/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/`
  - `tests/unit/di_effect_tooling/repo/task_branch/`
  - `tests/unit/di_effect_tooling/repo/autonomy/test_execution_capsule.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/`

- Interfaces, migrations, or operational risks:

  - Additive JSON fields only.
  - Superseded planning corpus remains retained and read-only.
  - Current support remains runtime floor local planning/proof/evidence closure only.
