# Design: Derive OpenSpec Routing Signals

______________________________________________________________________

## Context

The repository already enforces static OpenSpec taxonomy integrity through live capability
boundary docs, proposal routing metadata, delta validation, and the generated taxonomy
overview block in `openspec/specs/README.md`. That proves the live taxonomy is MECE at one
point in time, but it does not yet expose how that taxonomy is actually exercised across
active and archived changes.

Current split or merge decisions therefore still require maintainers to manually inspect
proposal history. The metadata needed for a derived signal surface already exists in active
and archived `proposal.md` files, so the missing piece is a reusable projection that turns
that tracked metadata into evidence without inventing another truth surface.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- derive routing-signal evidence from existing OpenSpec proposal metadata and live boundary
  docs;
- reuse one shared proposal-routing parser across completeness checks and signal generation;
- publish canonical machine-readable routing evidence under the existing OpenSpec artifact
  root and wire it into current probe or policy surfaces.

**Non-Goals:**

- promoting or splitting capabilities automatically based on route counts;
- introducing a tracked manual registry for routing history or category popularity;
- changing official OpenSpec lifecycle semantics or archive locations.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate`
  - `openspec archive`

- Repo-local extensions retained:

  - live `design.md` boundary docs as the routing registry;
  - repo-local completeness and taxonomy checks;
  - repo-local evidence and probe scripts under `scripts/`.

- Rejected parallel workflow:

  - a second tracked taxonomy-history registry or hand-maintained route inventory was
    rejected because it would duplicate information already derivable from proposals and
    boundary docs.

______________________________________________________________________

## Decisions

- Shared routing parser: move proposal-routing parsing into a reusable repo helper so
  completeness checks and route-signal generation share identical interpretation of
  `primary invariant=` and `via=` metadata.
- Derived evidence, not live truth: routing signals will be emitted as generated evidence
  under `var/artifacts/openspec/` and never as a second live taxonomy source under
  `openspec/specs/`.
- Live registry stays authoritative: signal generation resolves live owners from
  `openspec/specs/<capability>/design.md` first, then overlays proposal history from active
  and archived changes.
- Advisory semantics: low historical usage, zero-usage sub-capabilities, or hotspot counts
  remain decision inputs for maintainers; they do not automatically fail validation or
  rewrite the live capability map.
- Existing surfaces first: route-signal generation is wired into current policy or probe
  flows instead of adding a separate bespoke orchestration path.

______________________________________________________________________

## Risks / Trade-offs

- Sparse history risk: recent routing metadata exists only for newer archived changes, so
  early signals may under-report older capability usage.
  Mitigation: mark missing-history or no-signal states explicitly instead of treating them
  as hard failures.
- Misread evidence risk: maintainers could mistake route frequency for normative ownership.
  Mitigation: keep the live boundary docs as the only truth source and label the artifact as
  advisory evidence.
- Parser drift risk: duplicating proposal parsing between checks and reporting would create
  inconsistent results.
  Mitigation: centralize parsing in one shared helper and update existing checks to consume it.

______________________________________________________________________

## Migration Plan

- Extract or add shared proposal-routing parsing helpers under `di_effect_tooling.repo`.
- Implement a routing-signal generator that combines live taxonomy ownership with active and
  archived proposal metadata.
- Publish canonical routing-signal artifacts under `var/artifacts/openspec/`.
- Wire the generator or its command surface into existing OpenSpec policy or probe flows.
- Update focused docs and unit tests, then validate with existing OpenSpec and repo-local
  checks.

______________________________________________________________________

## Open Questions

- None. The remaining choice is implementation shape inside the existing repo-local
  evidence surfaces.
