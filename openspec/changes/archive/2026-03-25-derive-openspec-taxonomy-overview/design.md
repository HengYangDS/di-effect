# Design: Derive OpenSpec Taxonomy Overview

______________________________________________________________________

## Context

The repository has already converged on the right live taxonomy truth surface: each
capability publishes a checked `design.md` boundary doc, and active proposals must route
modified capabilities through the sub-capability labels declared there. That is the
machine-checkable routing registry.

The remaining weakness is the human-readable overview. `openspec/specs/README.md` repeats
live capability topology, invariants, routing questions, and sub-capability ownership in a
second hand-authored table. Even if the duplicate happens to match today, it creates a
second update path and weakens MECE over time.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- make the published taxonomy overview a derived projection of live boundary docs;
- keep the live taxonomy single-sourced at `openspec/specs/<capability>/design.md`;
- add a small sync and validation layer that reuses existing taxonomy parsing logic;
- wire the new contract into existing OpenSpec policy execution and probe surfaces.

**Non-Goals:**

- inventing a separate capability registry file;
- changing official OpenSpec lifecycle locations or archive semantics;
- changing the current top-level capability split unless live boundary docs themselves change.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec/specs/<capability>/spec.md` remains the only normative current-truth surface;
  - `openspec/changes/<slug>/` and `openspec archive <slug>` remain the lifecycle authority;
  - `openspec validate --all` remains the official baseline validator.

- Repo-local extensions retained:

  - live capability `design.md` boundary docs remain the repository routing registry;
  - repo-local checks continue to validate taxonomy structure and now also validate the
    derived overview projection;
  - a repo-local maintenance script rewrites only the generated overview block in
    `openspec/specs/README.md`.

- Rejected parallel workflow:

  - a separate tracked taxonomy registry file was rejected because it would create a second
    truth surface beside the live boundary docs and reintroduce the drift this change is
    meant to remove.

______________________________________________________________________

## Decisions

- Boundary docs stay canonical: the only tracked taxonomy registry remains the live
  `openspec/specs/<capability>/design.md` boundary docs.
- README overview becomes derived: the capability map in `openspec/specs/README.md` will be
  rendered from boundary docs inside a generated block rather than maintained manually.
- Reuse existing parsing helpers: `di_effect_tooling.repo.openspec_taxonomy` will grow the
  minimum helper surface needed to read live boundary metadata and render the overview.
- Keep sync narrowly scoped: the maintenance command will rewrite only explicit generated
  markers so authored narrative outside the block stays intact.
- Make drift executable: repo-local validation and the OpenSpec toolchain probe will fail if
  the published overview block is missing or stale relative to the live boundary docs.

______________________________________________________________________

## Risks / Trade-offs

- Generated documentation can feel less direct to edit: mitigated by keeping the generated
  block small and making the sync command obvious in the failure message.
- Boundary doc mistakes will now break overview sync: mitigated by existing boundary-doc
  checks and by failing fast where the true source is already wrong.
- Another repo-local check adds one more command to maintain: mitigated by reusing the same
  taxonomy parser and plugging into existing policy/probe entry points instead of building a
  separate registry system.

______________________________________________________________________

## Migration Plan

- Add explicit generated markers to the taxonomy overview portion of
  `openspec/specs/README.md`.
- Extend the shared taxonomy helper to expose the metadata needed to render the overview.
- Add one sync script and one validation script that both derive expected content from the
  same helper.
- Wire the validation into `run_policy.py` and `run_spec_toolchain_probe.py`.
- Regenerate the overview block and validate with targeted tests plus OpenSpec checks.

______________________________________________________________________

## Open Questions

- None at this time.
