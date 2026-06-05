# Design: IR Family Contract Records

---

## Context

`TerminalIRFamily` lives in the terminal tooling runtime even though the shape describes a shared IR
taxonomy unit. The framework membrane slice already moved selected framework admission facts into
`di-effect-contracts`; IR-family records should follow the same ownership pattern so terminal
architecture, proof packs, provider-boundary checks, and capability topology projections do not
invent parallel row shapes.

---

## Goals / Non-Goals

**Goals:**

- Put the reusable IR-family record, schema version, normalizers, builder, and validators in
  `di-effect-contracts`.
- Keep terminal architecture responsible for the terminal default rows and required terminal ids.
- Remove the terminal-local record class instead of preserving a forwarding alias.

**Non-Goals:**

- No expansion of the IR taxonomy.
- No backend provider execution or framework activation.
- No new dependency, registry, CLI, or adapter.
- No migration of data-platform topology records in this slice.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `ir-governance` owns IR taxonomy, canonical record expectations, and backend ownership limits.

- Repo-local extensions retained:

  - Terminal architecture helpers still publish the repo-local target contract and default IR-family
    rows.
  - Repo-local OpenSpec archive checks still guard live spec synchronization.

- Rejected parallel workflow:

  - Keeping `TerminalIRFamily` under tooling would leave each non-terminal consumer to define its
    own equivalent shape or import terminal runtime internals.

---

## Decisions

- Extract `IRFamily` into `di_effect_contracts.repo.ir.families`: the row is a shared contract
  object, not a terminal runtime behavior.
- Add `IR_FAMILY_SCHEMA_VERSION` to each projection: downstream artifacts can distinguish the shared
  record shape without inferring version from the terminal contract envelope.
- Keep terminal validation of required ids local: terminal architecture owns its selected subset,
  while the shared validator owns generic row validity, duplicate detection, required ids, and rail
  coverage.
- Delete the terminal-local record module: preserving an alias would create split authority and hide
  call sites that should depend on the shared contract.

---

## Risks / Trade-offs

- Import churn: terminal code must import the shared type directly. Mitigation: update focused tests
  and let import-boundary checks reject alias shells.
- Payload addition: IR-family rows gain `schema_version`. Mitigation: this is additive and covered
  by tests.

---

## Migration Plan

- Add the shared contract module and focused unit tests.
- Update terminal architecture to import `IRFamily` and shared validation helpers.
- Remove the terminal-local record class.
- Archive the OpenSpec change and run focused validation.

---

## Open Questions

- None for this slice.
