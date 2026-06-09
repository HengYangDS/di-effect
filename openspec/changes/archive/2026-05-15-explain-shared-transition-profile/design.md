# Design: explain-shared-transition-profile

---

## Context

Current documentation evidence:

- `openspec/specs/kernel/spec.md` requires governance and capability rails to share the same
  transition chain and user-facing mental model.
- `openspec/specs/kernel/spec.md` also requires the transition pack catalog to expose current
  governance and capability pack manifests without implying execution.
- `openspec/specs/kernel/spec.md` now requires Gate A profiles to be statically explainable before
  observe/advise runtime commands.
- Path:

  ```text
  docs/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
  ```

  keeps the subject-transition kernel as the shared governance/capability boundary.

Current code evidence:

- `di_effect_contracts.repo.transitions.runtime.context.profiles.TransitionProfile` is already the
  shared human-facing transition profile contract.
- `coerce_transition_profile` already accepts mapping rows and normalizes profile identity, rail,
  mode, proofs, commands, evidence sinks, and interventions.
- `di_effect_tooling.repo.transition_packs.catalog` already exposes all current governance and
  capability pack manifests.
- `di_effect_tooling.repo.transition_packs.explain` as of 2026-05-15 explains external governance
  profiles by projecting them into `TransitionProfile` and selecting the governance pack.

---

## Goals / Non-Goals

**Goals:**

- Make one static command explain both governance and capability profiles.
- Keep external governance loading owned by governance.
- Keep shared profile coercion owned by contracts.
- Select packs from the current catalog, not from duplicated local constants.
- Keep ambiguous capability selection explicit and token-light.

**Non-Goals:**

- No new profile schema beyond the existing `TransitionProfile` mapping projection.
- No provider execution, proof execution, IO, Chronicle writes, projection publication, or mutation.
- No target package renames or runtime floor boundary changes.

---

## Decisions

- Add a generic profile explanation entrypoint in `di_effect_tooling.repo.transition_packs.explain`.
  It will load JSON, auto-detect external governance vs shared `TransitionProfile`, and delegate
  external governance files to the governance-owned loader.
- Add `--kind` only as an override. Auto remains the default to keep the UX simple.
- Add `--pack` only as a disambiguator. Governance profiles keep selecting the governance pack
  automatically; capability profiles can select `data-pipeline`, `orchestration-compiled-source`, or
  `orchestration-projection`.
- Treat missing, unknown, or ambiguous pack selection as diagnostics. Static explanation still
  returns a payload unless JSON loading or contract coercion fails.
- Preserve the existing schema version and runtime posture shape so agents do not need a second
  parser.

---

## Risks / Trade-offs

- Auto-detection is intentionally conservative. A mapping with external governance sections is
  treated as external governance; otherwise it is coerced as a shared `TransitionProfile`.
- Capability rail alone can map to multiple packs. The command reports ambiguity and asks for
  `--pack`, rather than silently guessing.
- `TransitionProfile` as of 2026-05-15 does not carry a first-class `pack_id`; this design reads
  optional `metadata.pack.id` / `metadata.pack_id` only as a convenience and keeps `--pack` as the
  explicit CLI control.

---

## Migration Plan

- Add shared profile explanation helpers.
- Extend the CLI with `--kind` and `--pack`.
- Add tests for external governance compatibility, capability pack selection, and ambiguity
  diagnostics.
- Update the kernel spec and archive the OpenSpec change after validation.
