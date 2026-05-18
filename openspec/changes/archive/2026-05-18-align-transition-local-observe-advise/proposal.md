# Proposal: Align Transition Local Observe/Advise

---

## Why

The external governance command now produces six explicit local filesystem artifacts when
`--filesystem-runtime` is requested: state, advice, proof, evidence, Chronicle, and projection. The
shared transition/workcell local apply runtime still produces only proof, evidence, Chronicle, and
projection.

That leaves the capability rail weaker than the governance rail for humans and agents. A quant or
data-platform capability workcell can prove commands and write evidence, but it lacks the same
bounded state snapshot and advice artifact that make the next step cheap to inspect and resume.

## What Changes

In scope:

- Inject the existing filesystem state scanner and advice producer into the shared transition local
  filesystem apply closure.
- Place external governance state snapshots under the profile-declared evidence sink instead of a
  generic default state sink.
- Project state/advice execution flags through workcells, transition capsules, and runtime posture.
- Keep all new artifacts bounded refs only; no provider execution, provider persistence, mutation,
  rollback, block mode, or auto mode is enabled.

Out of scope:

- AI/model-backed advice generation.
- Provider execution or provider persistence.
- Mutation, rollback, block mode, or auto mode.
- Python 3.12+ target topology activation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-local-filesystem-observe-advise; reuse=extend; change=shared
  transition local apply closure MUST emit state and advice refs before proof/evidence closure and
  project their execution state through workcells and capsules; facet:surface=cli,schema;
  facet:consumer=agent,human; facet:authority=repo-local
- `provider-boundaries`: subject=local-filesystem-provider-membrane; reuse=extend; change=local
  state/advice artifacts MUST remain bounded local refs and MUST NOT imply provider execution,
  persistence, mutation, rollback, block, or auto support; facet:surface=schema;
  facet:authority=repo-local
- `data-platform`: subject=capability-local-filesystem-closure; reuse=extend; change=current LTS
  capability profiles using local filesystem apply closure MUST receive the same state/advice
  evidence refs as governance profiles; facet:surface=cli,schema; facet:consumer=agent,human

## Impact

- Affected implementation:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/runtime/local_filesystem.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/running.py`
  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/workcells.py
    ```

  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py`

- Affected tests:

  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`
  - `tests/unit/di_effect_governance/test_external_cli.py`

- Risks:

  - Local apply evidence ref counts increase by two for state and advice artifacts.
  - Existing unsupported provider/mutation posture remains unchanged.
