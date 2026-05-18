# Proposal: Project Workcell Observe/Advise Refs

---

## Why

Local filesystem apply now writes state and advice artifacts, and advice artifacts contain bounded
action rows. The compact workcell and capsule still expose only the merged evidence refs plus
boolean state/advice flags. That forces humans and agents to scan mixed evidence refs to find the
state snapshot or advice artifact, which wastes context and weakens handoff.

The next improvement is a projection-only change: carry existing role-specific scanner/advice refs
from outcome metadata into workcell and capsule payloads. This keeps artifacts external and bounded
while making the useful refs directly addressable.

---

## What Changes

In scope:

- Add `state_refs` and `advice_refs` to transition workcell payloads when adapter metadata contains
  scanner/advice refs.
- Project the same refs into transition context capsules.
- Include compact state/advice ref counts in workcell and capsule summaries.
- Keep the projection read-only and ref-only; do not read or embed advice JSON payloads.
- Update kernel spec and focused transition profile-flow tests.

Out of scope:

- Parsing advice artifact rows inside workcell/capsule builders.
- Embedding state snapshot or advice payload contents.
- Provider execution, provider persistence, mutation, rollback, block mode, or auto mode.
- Changing filesystem adapter invocation order.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-workcell-observe-advise-refs; reuse=extend; change=transition
  workcells and capsules MUST carry role-specific state/advice refs when the local observe/advise
  runtime produced them; facet:surface=schema,cli; facet:consumer=agent,human;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/workcells.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/running.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`

- Interfaces and risks:

  - Additive JSON fields only.
  - Existing `evidence_refs` and boolean semantics remain unchanged.
  - Payload size stays bounded to ref lists already present in outcome metadata.
