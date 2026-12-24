# Proposal: Current Study Status In The Research Pages

## Why

The research index and the status line of each study state whether its recommendations were
promoted: a decision record or an OpenSpec Change proposal took one up, the study names it, or
nothing has (`docs/research/README.md`, "Status"). Since the studies were written, the carrier
Changes of the ruling-and-code-differences Promotion Map landed, DR-0051 rejected R2 of the
companion-services study, and the Change `dolphindb-adapter-repairs` took up R3 of the DolphinDB
ecosystem study. The page status lines, the index rows and the template no longer match those
records. The front matter `state` of the same pages is the ETHOS document lifecycle (canonical or
archived), not the study Status; the Change `docs-canonical-state` set it to canonical, and the
index says nowhere that the two are separate.

## What Changes

- The `**Status**` line of the studies whose status the records have changed:
  `ruling-and-code-differences` is Promoted by its landed carrier Changes;
  `data-platform-companion-services` names R2 rejected by DR-0051 and removed by the Change
  `governance-access-model-removal`, with the optional `otel-otlp` extra of R7 undecided;
  `dolphindb-ecosystem` names R3 taken up by the landed Change `dolphindb-adapter-repairs` and R1
  holding in the lock without a citing record; `check-and-suite-time` states the proof that passed
  on 2026-11-28 and a CI pipeline that exists, neither named there yet. It stays Candidate.
- Their rows in `docs/research/README.md` follow, and the README states that the front matter
  `state` is the document lifecycle, independent of the study Status.
- `docs/research/template.md` tells authors `state: canonical` and lists every Status.

`dolphindb-evaluation` and `platform-governance-patterns` stay Candidate: no record or Change
proposal took up their recommendations.

Out of scope: promoting any recommendation; rewriting study evidence; the 376 report-only
paradigm findings.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. Study pages and their index change; no requirement changes.

## Impact

- `docs/research/README.md`, `docs/research/template.md`,
  `docs/research/ruling-and-code-differences.md`, `docs/research/data-platform-companion-services.md`,
  `docs/research/dolphindb-ecosystem.md`, `docs/research/check-and-suite-time.md`.
