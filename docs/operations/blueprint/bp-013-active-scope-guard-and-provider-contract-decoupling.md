# P5/P6 Active Scope Guard (Provider Contract Decoupling + Retired-Term Regression Prevention)

- **Status**: Archived
- **Last Updated**: 2026-03-19

## Batch Goal

1. Remove the provider contract's hard-coded dependence on `control_plane` as a mandatory primary
   path so that historical orchestrators are not treated to satisfy the stated contract
   architecture.
1. Add an active-scope regression gate to block unqualified reuse of noncanonical runtime-brand
   token families in current control-plane files.

---

## Delivered in This Batch

1. `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli`
   `work_tracking/provider_contract.py`
   ([implementation][implementation-provider-contract-implementation]):

   - `REQUIRED_CORE_PROVIDERS` now converges on `gitlab`.
   - The "non-primary-provider behavior" check now uses a generic `allowed` list instead of a
     hard-coded `control_plane` rule.

1. Added `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance`
   `language/retired_terms.py` ([implementation][implementation-retired-terms-implementation]):

   - Scans only active control-plane files.
   - Blocks noncanonical runtime-brand task, proof-runner, and goal-synthesis token families.
   - Allows explicitly historical context lines such as `historical`, `retired`, `transitional`,
     `migration`, and `compatibility` to avoid false positives in archival explanations.

1. `packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly`
   `cutover/projection.py` ([implementation][implementation-projection-implementation]):

   - Adds an `active-scope retired term gate` to the `residue_erasure` stage.

1. Test coverage added:

   - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/language`
     `test_retired_terms.py` ([proof][proof-test-retired-terms-implementation])
   - `tests/unit/di_effect_tooling/repo/commands/checks/runtime/work_tracking`
     `test_provider_contract.py` ([proof][proof-test-work-tracking-provider-implementation])
   - `tests/unit/di_effect_tooling/repo/autonomy/rollout/test_cutover_projection.py`
     ([proof][proof-test-cutover-projection-implementation])

---

## Design Meaning

1. The control-plane contract moves from "a specific non-primary provider must exist" to a unified
   rule set of "primary + adapter + other non-primary providers," making complete
   compatibility-provider removal easier.
1. P6 cleanup moves from manual grep-based review to staged automated blocking, which is much more
   reliable for long-term regression prevention.

---

## Follow-On Batches

1. Continue shrinking the contextual allowance for retired terms in active files until historical
   wording survives only in tightly bounded archive contexts.
1. Add an optional `active-scope retired term` gate to `di-effect policy run` so daily policy checks
   and cutover gates enforce the same rule set.
1. Further trim `docs/planning/archive/cutover/co-*` by theme and push historical narration deeper
   into the archive surface.

[implementation-projection-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/rollout/assembly/cutover/projection.py
[implementation-provider-contract-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py
[implementation-retired-terms-implementation]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/language/retired_terms.py
[proof-test-cutover-projection-implementation]: ../../../tests/unit/di_effect_tooling/repo/autonomy/rollout/test_cutover_projection.py
[proof-test-retired-terms-implementation]: ../../../tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/language/test_retired_terms.py
[proof-test-work-tracking-provider-implementation]: ../../../tests/unit/di_effect_tooling/test_work_tracking_provider.py
