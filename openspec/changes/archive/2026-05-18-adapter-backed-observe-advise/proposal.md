# Proposal: Adapter Backed Observe Advise

---

## Why

The shared transition runtime already has a bounded local filesystem adapter closure for `apply`.
That closure writes state, advice, proof, evidence, Chronicle-ready event, projection, workcell, and
capsule refs without provider execution or mutation.

The next readiness slice is `adapter-backed-observe-advise`, but the shared `advise` effect still
stayed projection-only even when a caller explicitly requested `--filesystem-runtime`. That made
observe/advise continuation weaker than apply and weaker than the external governance runtime:
agents could inspect a plan, but could not get the same compact local refs unless they escalated to
`apply`.

## What Changes

In scope:

- Allow `di-effect repo transition run --effect-level advise --filesystem-runtime` to run the
  explicit local filesystem adapter closure.
- Reuse the existing scanner, advice producer, proof runner, evidence publisher, Chronicle
  publisher, projection publisher, workcell, and capsule path.
- Advance the readiness capsule default governance slice to mutation-gate promotion after
  adapter-backed observe/advise is current support.
- Keep default `dry-run` and projection-only `advise` side-effect free.
- Keep provider execution, provider persistence, mutation, rollback, block mode, and auto mode
  unsupported.
- Label local advise evidence and Chronicle events as `advise` rather than `apply`.

Out of scope:

- Provider execution or provider persistence.
- Mutation, rollback, block mode, or auto mode.
- AI/model-backed advice.
- Python 3.12+ topology activation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-local-filesystem-observe-advise; reuse=extend; change=explicit local
  filesystem advise runs MUST produce bounded adapter refs through the same workcell/capsule
  contract as local apply while projection-only advise stays side-effect-free;
  facet:surface=cli,schema; facet:consumer=agent,human; facet:authority=repo-local
- `provider-boundaries`: subject=local-filesystem-provider-membrane; reuse=extend; change=local
  filesystem advise closure MUST stay a local closure only and MUST NOT imply provider execution,
  provider persistence, mutation, rollback, block, or auto support; facet:surface=schema;
  facet:authority=repo-local
- `data-platform`: subject=capability-local-filesystem-closure; reuse=extend; change=current LTS
  capability profiles MAY gather bounded observe/advise evidence through explicit local filesystem
  advise runs before apply escalation; facet:surface=cli,schema; facet:consumer=agent,human

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/execution.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/running.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/runtime/local_filesystem.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/run_cli.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/workcell/cli.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/projection.py`
  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/providers.py
    ```

  - `tests/unit/di_effect_tooling/repo/transition_packs/test_profile_flow.py`
  - `tests/unit/di_effect_tooling/repo/transition_packs/test_readiness.py`

- Interfaces and risks:

  - Additive behavior behind explicit `--filesystem-runtime`.
  - Existing default `advise` remains projection-only.
  - Local proof commands can run in explicit local filesystem advise when the profile declares
    replay commands.
