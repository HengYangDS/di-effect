# Proposal: complete-transition-gates-1-4

---

## Why

The current transition surface has a useful Gate A start:

- list packs
- render profile templates
- statically explain profiles

The next gap is a complete low-risk vertical path. Users and agents need to check profiles, select
packs through one authority, build a provider-neutral plan, and perform a controlled observe/advise
run without enabling mutation, rollback, provider persistence, or proof execution by surprise.

---

## What Changes

In scope:

- Phase 1: improve Gate A UX with profile diagnostics, next actions, `profile-check`, and rail-based
  template defaults
- Phase 2: make pack selection a shared helper and add first-class `pack_id` profile support
- Phase 3: add `di-effect repo transition plan --profile <profile.json>`
- Phase 4: add `di-effect repo transition run --profile <profile.json>` as a controlled
  observe/advise run that emits run/outcome payloads without mutation or provider persistence

Out of scope:

- enabling mutation, block, auto, rollback, provider persistence, or provider writes
- executing arbitrary proof commands in the unified `transition run` path
- changing current runtime line compatibility or package topology

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-gates-1-4; reuse=extend; change=The command plane must provide a
  complete Gate A-DryRun/Gate B/Gate C observe-advise transition path from pack discovery and
  profile templates through static profile checks, canonical pack selection, provider-neutral
  planning, and controlled run/outcome projection; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_contracts.repo.transitions.runtime.context.profiles`
  - `di_effect_tooling.repo.transition_packs.*`
  - command-plane registry catalog
  - transition pack CLI/unit tests
  - `openspec/specs/kernel/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing profile JSON remains accepted; `pack_id` is additive.
  - Existing explain/template commands remain compatible.
  - New plan/run commands are intentionally constrained to observe/advise and do not execute proofs
    or providers.
