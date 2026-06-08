# Design: OpenSpec Spec Topology Quality

---

## Context

Current repo-local validation treats each live spec file independently for layout and modal verb
checks. Separate checks validate proposal metadata, capability profiles, taxonomy projection, and
control-plane audit evidence. None of those surfaces owns duplicate heading diagnostics across the
live spec graph.

---

## Decisions

### Keep topology diagnostics in validation helpers

The canonical implementation belongs with `openspec_spec.validation.checks`, because duplicate
requirement and scenario headings are properties of spec text, not of proposal routing or archive
lifecycle state.

### Make the cross-spec contract explicit

The helper accepts path/text pairs and returns typed `OpenSpecSpecFinding` rows. Per-file duplicate
requirements and scenarios are blocking topology findings. Cross-capability duplicate scenario
titles are also reported because scenario names are used as human deltas, review anchors, and
coverage signals.

### Do not mutate specs from diagnostics

The check only reports topology ambiguity. Renaming, merging, or splitting requirements still needs
an explicit OpenSpec change.

---

## Consequences

- Future CLI or audit surfaces can reuse the same topology helper instead of re-parsing Markdown.
- The first phase is intentionally small: it establishes an executable topology contract before
  broader MECE classification or facet coverage scoring.
