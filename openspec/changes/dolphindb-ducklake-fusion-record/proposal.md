# Proposal: Record the Lake Heritage Design as DR-0059

## Why

The owner asked for an upper-level design that fuses DolphinDB, DuckLake and this repository's
design, derived from the business need and free to break earlier choices, covering unified
authentication, business and data modeling, DQC, primary and backup comparison, repair and
fusion, orchestration and resource governance. An expert committee of eight roles met in three
rounds, reached a consensus, and the owner accepted its first decision: historical authority
moves to the open-format lake and DolphinDB becomes a rebuildable projection. The rulings, their
reasoning and the trade-offs outlive one Change and belong in a decision record; the Docs
Registry says a record enters the tree decided, through an accepted Change. This Change records
DR-0059 as the final design and carries the full design, the decision register, the open owner
questions, the proof gates and the roadmap.

## What Changes

- Rewrite `docs/decisions/dr-0059-dolphindb-ducklake-fusion.md` into the final design record: the
  open-format lake as one historical authority with a frozen archive and a rebuildable DolphinDB
  projection; the two policy zones and the catalog as the only boundary; the three-layer time
  contract with an immutable claims table and an as-of-k derived view; retention, single-writer
  consistency and expiry; the domain objects, claims, verdicts and versioned rules; three-state
  quality gates with bounded replacement and waivers; identity, policy as code and audit; and the
  orchestration and resource boundary. The record lists the rejected alternatives, the Candidate
  routes, the open owner questions and the revisit conditions.
- Update the DR-0059 row in `docs/decisions/README.md` to the record's title, status and date.
- Rewrite the Change's `design.md` to the full design with the decision register, the reasoning
  and trade-offs, the owner questions O2–O8, the unverified items and proof gates, the spec
  deltas and the Change sequence; rewrite `tasks.md` to the record's tasks.

Breaking direction (recorded, not carried as a spec delta here): the design reverses the
`data-platform` MUSTs that make DolphinDB the only primary system of record and SeaTunnel the
primary ingest, and it stops new exports to the archive lake. Those MUSTs, the tests that pin
them, and the `archive-lake`, `research-lake`, `research-factors` and new governance requirements
change with the implementing Changes that the design names.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records the decision and the design; it changes no requirement and sets
`skip_specs: true`. The specification deltas are listed in `design.md` and land with the
implementing Changes.

## Impact

- `docs/decisions/dr-0059-dolphindb-ducklake-fusion.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-ducklake-fusion-record/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change.
