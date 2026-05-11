# Proposal: CHANGE_TITLE

---

## Why

<!-- Explain the motivation, constraint, or opportunity. Why does this need to change now? -->

---

## What Changes

In scope:

- IN_SCOPE_ITEM

Out of scope:

- OUT_OF_SCOPE_ITEM

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

- `NEW_CAPABILITY_NAME`: subject=STABLE_SUBJECT; reuse=new|extract; primary
  invariant=PRIMARY_INVARIANT; reason=WHY_NO_EXISTING_LIVE_CAPABILITY_CAN_OWN_IT

### Modified Capabilities

- `EXISTING_CAPABILITY_NAME`: subject=STABLE_SUBJECT; reuse=reuse|extend|extract;
  change=LIVE_BEHAVIOR_CHANGE; facet:AXIS=VALUE[,VALUE]

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  <!-- Prefer live semantic repo paths. For executable behavior, prefer canonical command-plane
       references such as `di-effect <group> <command>` when behavior matters more than file
       placement. Do not cite noncanonical flat forms like
       `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/check_*.py`,
       `tests/unit/di_effect_tooling/repo/commands/test_check_*.py`, or noncanonical pre-split
       `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/...` helper
       shells. -->

  - REPO_PATH

- Interfaces, migrations, or operational risks:

  - RISK_OR_IMPACT_ITEM
