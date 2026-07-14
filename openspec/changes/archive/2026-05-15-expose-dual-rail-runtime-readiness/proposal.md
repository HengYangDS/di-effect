# Proposal: expose-dual-rail-runtime-readiness

---

## Why

The repository now has the core pieces of the dual-rail transition model: pack discovery, profile
templates, static checks, provider-neutral plans, controlled runs, local filesystem apply closure,
workcells, and agent capsules. What is still missing is the low-token truth surface that tells a
human or agent what the 2026-05-15 implementation supports, what is only target design, and what
implementation slice should run next.

Without that surface, long-running agentic work drifts back into chat-local planning: the agent has
to reread OpenSpec, pack builders, extraction corpus material, and prior chat decisions just to know
whether governance and capability support are current LTS facts or future goals.

---

## What Changes

In scope:

- Add a read-only `di-effect repo transition readiness` command.
- Project the current governance and capability packs into a stable readiness payload.
- Report current LTS support separately from unsupported provider, mutation, rollback, block, auto,
  and target-engine claims.
- Include a compact next-slice plan for adapter-backed observe/advise, mutation gates, and target
  topology activation.
- Add focused tests and command-plane registration.

Out of scope:

- Executing providers, persisting provider state, mutating repositories, rollback, block mode, or
  auto mode.
- Promoting P312 target topology or extraction corpus backend selections to current LTS support.
- Replacing pack manifests, profiles, transition plans, workcells, OpenSpec, or Chronicle.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=dual-rail-runtime-readiness; reuse=extend; change=The transition command plane
  exposes one read-only machine-readable readiness projection over governance and capability packs,
  current effect support, unsupported actions, target-only boundaries, and next implementation
  slices; facet:lifecycle=runtime,validation; facet:surface=cli,schema
- `data-platform`: subject=capability-readiness-current-lts; reuse=extend; change=Capability rail
  readiness identifies current data/orchestration pack support before any quant platform or target
  backend execution claim is treated as current support; facet:lifecycle=runtime,validation;
  facet:surface=cli,schema

---

## Impact

- Affected code/tests:

  - `di_effect_tooling.repo.transition_packs.readiness.projection`
  - `di_effect_tooling.repo.transition_packs.readiness.cli`
  - command-plane registry for `repo transition readiness`
  - transition pack readiness unit tests
  - public CLI command help tests

- Interfaces, migrations, or operational risks:

  - The new command is additive and read-only.
  - The payload is derived from existing pack manifests and provider membranes.
  - Target topology appears only as target or activation-gate metadata, not as execution support.
