# Design: Retire empty governance shells

______________________________________________________________________

## Context

The repository currently tracks three empty baseline artifacts and still carries policy, reporting,
and runbook machinery that exists only to manage those zero-entry files. That state keeps waiver
infrastructure alive after the debt is already gone.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Remove tracked baseline artifacts that no longer suppress any live findings.
- Remove `ty` baseline governance/reporting surfaces that only manage an empty baseline.
- Keep `run_ty` and `run_vale` operational without requiring empty placeholder files.

**Non-Goals:**

- Change the underlying lint/type rules.
- Add new baseline formats or replacement waivers.
- Retire the empty doc-size exemption shell in the same batch.

______________________________________________________________________

## Decisions

- Treat a missing tracked `ty` baseline as "no debt is grandfathered"; any live `ty` finding stays
  blocking.
- Treat a missing tracked `vale` baseline as an empty alert set so current findings surface
  directly.
- Remove the tracked `ty` baseline policy, report, wave-plan, and justfile surfaces instead of
  preserving governance around a zero-entry file.
- Remove stale `pydoclint` and `vale` baseline references from allowlists and runbooks once the
  tracked files are deleted.

______________________________________________________________________

## Risks / Trade-offs

- [Risk] Deleting a baseline artifact can expose hidden runtime assumptions. -> Mitigation: update
  runners first, then delete tracked files, then re-run policy.
- [Risk] Generated docs may drift after command and config removal. -> Mitigation: regenerate the
  quality inventory, governance mapping, and format-selection guide in the same change.
- [Risk] Teams may still expect the old refresh commands. -> Mitigation: remove stale runbook
  entries so the official surface no longer advertises them.

______________________________________________________________________

## Migration Plan

1. Remove the empty tracked baseline artifacts and `ty` baseline-only governance surfaces.
1. Update `run_ty` and `run_vale` to operate correctly without tracked baseline files.
1. Regenerate policy/governance docs and run full policy validation.
