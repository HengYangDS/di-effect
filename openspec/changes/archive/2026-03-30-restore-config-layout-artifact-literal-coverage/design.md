# Design: Restore config-layout artifact literal coverage

______________________________________________________________________

## Context

The live `proof-baseline` spec already describes OpenSpec and collaboration artifact default governance for `check_config_layout.py`, but the corresponding targeted regression tests never landed on the primary branch. The missing proof stayed inside a repo-global stash, which is not branch-local and therefore not an auditable or stable owner for proof residue.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- restore the missing proof surface for governed artifact-literal families
- keep runtime checker behavior unchanged
- close the stash residue through an isolated task branch and active OpenSpec change

**Non-Goals:**

- replay unrelated stash content onto `dev`
- change artifact-default ownership, paths, or checker routing
- introduce shims, re-exports, or new policy modules

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - `openspec validate`
  - active change artifacts under `openspec/changes/`

- Repo-local extensions retained:

  - capability routing through `proof-baseline`
  - targeted pytest coverage under `tests/unit/scripts/`

- Rejected parallel workflow:

  - blindly applying the global stash onto `dev`, because it would replay already-absorbed history and collapse proof recovery with unrelated residue

______________________________________________________________________

## Decisions

- Add one dedicated test module for the recovered cases so the existing config-layout test file stays stable and below size guardrails.
- Treat the work as proof-surface recovery under `proof-baseline` because the live runtime policy already exists and only regression evidence is missing.
- Use an isolated task worktree so stash closure is auditable before anything touches the primary branch.

______________________________________________________________________

## Risks / Trade-offs

- Risk: this active change overlaps an archived topic in history. Mitigation: scope the new change only to restoring proof that is absent from the current primary branch.
- Risk: Windows temp paths can create false failures in targeted pytest temp directories. Mitigation: use a short `--basetemp` during validation.

______________________________________________________________________

## Migration Plan

- land the dedicated test module and active OpenSpec change on the isolated task branch
- validate with targeted pytest and `openspec validate`
- merge the branch and then drop the replaced stash entry

______________________________________________________________________

## Open Questions

- None.
