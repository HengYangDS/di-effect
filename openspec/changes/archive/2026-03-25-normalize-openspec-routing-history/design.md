# Design: Normalize OpenSpec Routing History

______________________________________________________________________

## Context

The repository now has a derived route-signal surface, which is a necessary step toward a
dynamic MECE taxonomy. The remaining ambiguity is historical interpretation. Some archive
proposals were authored before the current sub-capability names stabilized, and some older
changes predate `via=` routing metadata entirely.

That ambiguity should be solved at the interpretation layer, not by rewriting archive
files. Archives are historical evidence. The durable contract has to come from live
boundary docs, which already own the current routing registry.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- let live boundary docs publish historical aliases for canonical sub-capabilities;
- normalize archived route history in derived evidence without loosening active proposal
  validation;
- make route-signal reports explicit about normalized aliases, unresolved aliases, and
  pre-routing metadata gaps.

**Non-Goals:**

- rewriting archived proposals to current labels;
- allowing active proposals to use historical aliases as valid `via=` labels;
- changing the live top-level capability set or using route counts as an automatic split or
  merge trigger.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec status --change <slug> --json`
  - `openspec instructions <artifact> --change <slug> --json`
  - `openspec validate`
  - `openspec archive`

- Repo-local extensions retained:

  - live `design.md` boundary docs as the routing registry;
  - repo-local proposal completeness validation;
  - repo-local routing-signal generation under `scripts/maintenance/`.

- Rejected parallel workflow:

  - a hand-maintained archive remapping file or archive rewrite pass was rejected because it
    would create a second history authority beside the tracked proposals and live boundary
    docs.

______________________________________________________________________

## Decisions

- Live boundary docs remain the only normalization contract. Historical aliases will be
  published as optional metadata alongside canonical sub-capability rows in
  `openspec/specs/<capability>/design.md`.
- Canonical labels stay strict for active work. Proposal validation will continue to accept
  only canonical first-column sub-capability names from live boundary docs.
- Alias resolution is report-only. The routing-signal generator may normalize archived
  aliases through the live boundary docs, but it will still report unresolved aliases and
  entries with no `via=` separately.
- Coverage limits stay visible. Reports will distinguish three states: normalized history,
  unresolved historical aliases, and pre-routing proposals with no route metadata.
- Split or merge decisions remain human governance decisions. Historical alias support
  improves evidence quality but does not automate topology changes.

______________________________________________________________________

## Risks / Trade-offs

- Boundary-doc complexity increases slightly.
  Mitigation: keep alias metadata optional and scoped to the route-history use case.
- Maintainers may confuse alias support with active-route support.
  Mitigation: keep active validation strict and document that aliases are historical only.
- Some archive routes may remain unresolved even after alias support.
  Mitigation: keep unresolved entries explicit in reports rather than guessing.

______________________________________________________________________

## Migration Plan

- Extend the live taxonomy helper to read optional historical alias metadata from boundary
  docs without changing canonical sub-capability parsing.
- Add historical aliases to the affected live boundary docs for the known archived route
  labels.
- Update route-signal generation to normalize archived aliases and to report normalized vs
  unresolved history separately.
- Update focused docs and tests, then validate and archive the change.

______________________________________________________________________

## Open Questions

- None. The known unresolved historical labels already map cleanly to live current-truth
  concerns.
