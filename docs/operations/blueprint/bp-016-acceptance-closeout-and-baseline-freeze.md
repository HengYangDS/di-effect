---
Status: stable
Date: 2026-04-14
---

# Acceptance Closeout and Baseline Freeze

- **Status**: Active
- **Last Updated**: 2026-03-27

## Conclusion

The local-first decoupling blueprint `P0 -> P8` completed final acceptance.

Final decision summary:

1. Passed: zero-residue gates are fully green on the active surface.
1. Passed: the primary control path converged on `control_plane` authority with `gitlab` projection,
   and the drill passed.
1. Passed: recoverability meets the bar; new-session checkpoint and handoff recovery anchors exist.
1. Passed: critical gates (`DocOS`, doc checks, `policy fast`) are fully green.
1. Passed: the historical GitLab-primary compatibility profile has been retired from active
   configuration, check scripts, and unit tests.
1. Passed: the IDE interaction surface converged on PyCharm + VS Code + CLI and no platform-specific
   acceptance branch remains.

---

## Acceptance Scope and Standards Mapping

This final acceptance follows
[`bp-004-implementation-program-and-residue-erasure.md`][runbook-bp-004-implementation-program-and-residue-erasure],
section `3.10 P8` and section `9. Final Decision (Hard Gate)`.

| Acceptance Item        | Standard                                                                     | Result |
| ---------------------- | ---------------------------------------------------------------------------- | ------ |
| Zero residue           | Active-surface historical residue stays at zero under gates                  | Pass   |
| Switchability          | Primary-provider switching drill succeeds without drift                      | Pass   |
| Recoverability         | A new session can resume from checkpoint / handoff                           | Pass   |
| Critical gates         | Documentation governance + policy gates + execution chain                    | Pass   |
| Compatibility closeout | Retired compatibility profile and hard-coded earlier entrypoints are removed | Pass   |

---

## Key Evidence

### Work Control Plane and Switching Capability

1. `var/artifacts/work_tracking/master_switch_drill/final.live.json` with `status=pass` and
   `failed_count=0`.
1. `var/artifacts/work_tracking/ops_cycle/w4_batch2.live.json` with `summary.status=pass` and
   `summary.failed_count=0`.
1. `var/artifacts/work_tracking/stability_window/w4_batch2.live.json` with `summary.status=pass`,
   `summary.evaluated_runs=5`, and `summary.peak_drift=0`.
1. `var/artifacts/autonomy/cutover_stage_rollout_report.w4_batch2.rerun.json` with `ok=true` and
   `failed_stages=0` across 8 stages.

### Recoverability Anchors for a New Session

1. `var/evidence/rollout/checkpoints/20260320T052422Z-p8-final-acceptance.json`
1. `var/evidence/rollout/handoffs/20260320T052422Z-p8-final-acceptance.md`

### Zero-Residue Gates

The following checks passed:

1. `di-effect repo check governance residue-boundary`
1. `di-effect repo check governance phase-selector-residue`
1. `di-effect repo check governance stage-markers`
1. `di-effect repo check artifacts backup-residue`
1. `di-effect repo check governance retired-terms`
1. `di-effect repo check governance semantic-naming`

### Documentation Governance (DocOS)

1. `di-effect docs release rollout --mode apply --from batch-00 --to batch-06 --continue-on-error`
1. `di-effect docs release rollout --mode check --from batch-00 --to batch-06 --continue-on-error`
1. [`docs/_meta/registry.toml`](../../_meta/registry.toml) was synchronized to
   `updated = "2026-03-20"`.

---

## Compatibility Closeout Result

The historical GitLab-primary compatibility profile has been retired:

1. Removed the related `contract_profiles`, `profiles`, and `gate.provider.foundation` entries from
   [`.config/tooling/mcp/assembly.toml`](../../../.config/tooling/mcp/assembly.toml).
1. Removed hard-coded profile literals from
   `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance`
   `policy/authority/ssot.py` ([implementation][implementation-ssot-implementation]).
1. Removed optional compatibility constraints from
   `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli`
   `work_tracking/provider_contract.py`
   ([implementation][implementation-provider-contract-implementation]).
1. Replaced the related unit tests with the canonical policy-mapped primary path and passed
   regression; the current mapped value is `agentic-team`.

---

## Baseline Freeze

Frozen scope:

1. Primary control paths: `control_plane` (single master) + `gitlab` (adapter / projection).
1. GitLab primary-path profile: the canonical policy-mapped profile, `agentic-team`.
1. Documentation-governance primary path: DocOS `batch-00 -> batch-06`.
1. Gate primary path:
   `di-effect docs check fast + di-effect policy run --mode fast --working-tree-scope +
   active-scope retired-term / naming gates`.

Post-freeze policy:

1. Do not restore the retired GitLab-primary compatibility profile unless an explicit rollback
   decision is made.
1. New or changed scripts must not reintroduce non-semantic naming or retired-term residue.
1. Validation becomes trigger-based: run the combined acceptance flow only on problem triggers, risk
   triggers, or major-change triggers using `ops_cycle + stability_window + cutover_stage_rollout`.

---

## Closeout Notes

This blueprint implementation phase is complete. The repository now moves into a problem-oriented
maintenance phase:

1. Trigger-based validation: run chain-acceptance scripts only when exceptions, risks, or major
   changes occur.
1. Change convergence: all new design changes now use the standard `openspec/changes/<slug>/`
   process instead of migration-wave management.
1. Cadence-document freeze: `17/18/19` remain historical evidence and are not expanded into a new
   target system.
1. IDE strategy: no more platform-specific exception state; all platforms pass through the same main
   acceptance gates.

---

## Post-Acceptance Regression Record (2026-03-24)

P8 acceptance passed on 2026-03-20, but a large documentation-governance refactor between 2026-03-21
and 2026-03-24 introduced gate regressions:

1. 664 files were left uncommitted, exceeding the autonomy budget.
1. `di-effect policy run` failed because new scripts violated the CLI framework contract.
1. `di-effect docs check fast` failed because of CHANGELOG EOF formatting issues.

Those regressions were fixed on 2026-03-24 and the gates returned to green; see
[`bp-008-execution-wave-status-and-next-batch.md`][runbook-bp-008-execution-wave-status-and-next-batch]
for the repair record.

Conclusion: the P8 acceptance decision itself remains valid. The regressions were introduced by
follow-up changes, not by a missed acceptance condition. Future large-scale refactors must follow
batched-commit discipline to avoid the same failure mode.

[implementation-provider-contract-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py
[implementation-ssot-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/policy/authority/ssot.py
[runbook-bp-004-implementation-program-and-residue-erasure]: ./bp-004-implementation-program-and-residue-erasure.md
[runbook-bp-008-execution-wave-status-and-next-batch]: ./bp-008-execution-wave-status-and-next-batch.md
