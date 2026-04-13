# Design: Retire Tier Dependency Alias Residue

______________________________________________________________________

## Context

`package-isolation` already treats assembly dependency contracts as the canonical package-boundary
truth. The remaining tier-dependency compatibility layer is only a naming shim over that policy:
an alias module, an alias script entrypoint, duplicate test residue, and several active docs still
teaching obsolete vocabulary.

That structure violates the repo's own convergence goals. One invariant should expose one canonical
surface. A dead compatibility layer that exists only to restate current truth is unnecessary
surface area.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Reduce package-boundary governance to one canonical naming and execution surface.
- Remove in-tree compatibility residue that no longer has tracked consumers.
- Keep the change narrow, reversible, and easy to validate.

**Non-Goals:**

- Redesign the assembly dependency contract model.
- Rename `SSOT-15` or re-sequence gate identifiers.
- Normalize historical archive wording beyond active operational surfaces.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - change-local `proposal.md`, `design.md`, `tasks.md`, and delta specs
  - `openspec validate --changes`

- Repo-local extensions retained:

  - `SSOT-15` as the stable gate identifier
  - repo-local OpenSpec completeness/path checks
  - repo-local Ruff baseline management for deleted test residue

- Rejected parallel workflow:

  - Keep a deprecated tier-dependency alias layer beside the canonical assembly dependency contract
    surfaces. This was rejected because there are no in-tree consumers and the extra surface only
    preserves duplicate language for one invariant.

- Simplest stable owner model:

  - `package-isolation` already owns package boundaries and allowed dependency direction, so this
    change stays inside that capability instead of creating a new governance subtype.

______________________________________________________________________

## Decisions

- Delete the tier-dependency alias module instead of forwarding to the canonical policy forever.
- Delete the alias script entrypoint instead of preserving a second operator command path.
- Remove duplicate alias-test baseline residue at the same time as file deletion.
- Update active docs and release notes to refer only to assembly dependency contracts.
- Leave archived OpenSpec history untouched in this slice because archive normalization is a
  separate concern from active-surface convergence.

______________________________________________________________________

## Risks / Trade-offs

- Risk: an out-of-tree local workflow may still call the removed alias script or import the alias
  module.
  Mitigation: keep the canonical script and policy module stable, and update active docs to point
  only at those surfaces.
- Risk: some historical narrative documents may still mention the obsolete term.
  Mitigation: this slice updates active governance surfaces now and leaves broader historical
  normalization for a separate change if it becomes necessary.

______________________________________________________________________

## Migration Plan

- Remove alias code and duplicate test residue.
- Update active operator-facing docs and release notes to canonical terminology.
- Remove stale lint-baseline rows that reference deleted files.
- Validate the narrowed surface with OpenSpec checks plus targeted lint/test runs.

______________________________________________________________________

## Open Questions

- None for this slice.
