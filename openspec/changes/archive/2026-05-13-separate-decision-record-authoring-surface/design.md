# Design: Separate Decision Record Authoring Surface

---

## Context

`decision-update` mutates ADR and DEC primary records by changing metadata, frontmatter, and the
newest ledger row, then refreshing generated decision artifacts. Keeping that command under
`docs check quality` made a check family capable of writing authoritative decision history.

---

## Goals / Non-Goals

**Goals:**

- Give ADR/DEC mutation a canonical authoring surface: `di-effect docs decision update`.
- Keep `di-effect docs check quality` focused on validation commands.
- Move the mutation runtime into a decision-record authoring namespace.
- Keep ledger and versioning invariants unchanged while the command surface changes.

**Non-Goals:**

- Do not add a forwarding shell for the retired `docs check quality decision-update` path.
- Do not rewrite decision prose or change the decision record schema in this change.
- Do not change generated artifact validation semantics.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change <slug>`
  - `di-effect repo openspec official validate --changes`
  - `di-effect repo openspec official archive <slug> --yes`

- Repo-local extensions retained:

  - Command-plane registry metadata under
    `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - Documentation decision checks and runtimes under `di_effect_tooling.docs`
  - Repository OpenSpec completeness and policy gates

- Rejected parallel workflow:

  - A deprecated quality command that writes records. It would keep the wrong mental model visible
    in help output and continue to blur validation with authoring.

---

## Decisions

- Decision mutation is a documentation authoring concern, not a quality-check concern. The canonical
  command path is therefore `docs decision update`.
- The mutation runtime lives under `di_effect_tooling.docs.decisions` so callers do not depend on a
  quality namespace for writes.
- The old quality command is removed instead of forwarded. Repository rules reject forwarding shells
  as compatibility shields, and a hard command removal makes the command-plane contract truthful.
- Generated decision artifacts still refresh from the update runtime because they are derived from
  the primary record after a successful authoring event.

---

## Risks / Trade-offs

- Existing local habits that call `di-effect docs check quality decision-update` fail fast.
  Mitigation: command-plane help publishes the new `di-effect docs decision update` path.
- The runtime still uses decision artifact synchronization helpers from the quality subtree.
  Mitigation: those helpers are shared generated-artifact mechanics and remain invoked only after
  the primary authoring write succeeds.

---

## Migration Plan

- Register `docs decision` in the command-plane catalog.
- Add a concrete `di_effect_tooling.docs.decisions.command` Typer surface.
- Move the update runtime to `di_effect_tooling.docs.decisions.lifecycle.update`.
- Remove the quality-family `decision-update` command and tests.
- Update unit and command-plane tests to prove the new command surface.

---

## Open Questions

- None.
