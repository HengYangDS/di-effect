# Design: Complete the Decision Records to the beta.16 Index and Restoration Form

## Context

The beta.16 documentation contract (`docs-registry.md`, "Decision records") states the index's
content and, under "The life of a record" item 7 "Nothing leaves", that a record once on the
accepted branch and removed before this form "comes back as it last was, with its front matter
brought to the keys above, `restored_from`, and the banner, whose date is the day it stopped
governing"; item 8 keeps a record that no longer governs in the sections it was written in.

At `abc56d5a3`, `docs/decisions/` holds 54 records, the README and the appendix pages. The README
keeps the earlier form: rule paragraphs, a two-column `Number | Record` table and an `Earlier
series` table whose lines name 13 withdrawn records. The 13 old files are present at `6726a0f6a^`
and removed by `6726a0f6a`. The nine numbered ones are
`adr/archive/adr-019-visualization.md`,
`adr/accepted/adr-038-repo-ontology-and-projection-control-plane.md`,
`adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md`,
`dec/accepted/dec-001-open-spec-governance.md`,
`dec/accepted/dec-003-architecture-tooling-likec4.md`,
`dec/accepted/dec-008-openspec-only-sdd-toolchain.md`,
`dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md`,
`dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md` and
`dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md`. The four
unnumbered ones are `dec/archive/dec-002-architecture-tooling-structurizr.md`,
`dec/archive/dec-005-superseded-sdd-tooling-selection.md`,
`dec/archive/dec-006-enterprise-agentic-control-plane.md` and
`dec/archive/dec-007-provider-boundary-and-single-master-enforcement.md`.

Each old file carries the ADR/DEC front matter (`id`, `kind`, `status`, `owner`, `date`,
`decision_version`, `decision_changed`, `record_reviewed`, `summary`, `supersedes`,
`superseded_by` and `links`) and a bullet block naming its status and dates. ADR-019 and the four
`dec/archive/` records are superseded; the other eight were accepted. The old index recorded the
successors: ADR-019 → DR-0018; ADR-038, ADR-039, DEC-001, DEC-003, DEC-008, DEC-009, DEC-010 and
DEC-011 → DR-0049; DEC-002 → DEC-003; DEC-005 → DEC-008; DEC-006 and DEC-007 → DEC-009. The old
bodies wrote relative links for the old sub-directories, and most point at files removed with
`6726a0f6a`.

## Goals / Non-Goals

- Goal: every number from 1 to 58 has a record file, and the index has one row for each number.
- Goal: each restored record has the contract front matter, the title, the banner and the body
  rules.
- Goal: the index is in the contract's form with no rule text.
- Non-goal: changing the ruling or the sections of any record (item 8).
- Non-goal: the appendix pages already in `docs/decisions/`.

## Decisions

### D1. Numbers

The nine removed records take the numbers the old index recorded for them: DR-0019 (ADR-019),
DR-0038 (ADR-038), DR-0039 (ADR-039), DR-0042 (DEC-001), DR-0043 (DEC-003), DR-0045 (DEC-008),
DR-0046 (DEC-009), DR-0047 (DEC-010) and DR-0048 (DEC-011). The four records of the earlier series
with no DR number take the next free numbers in series order: DR-0055 (DEC-002), DR-0056 (DEC-005),
DR-0057 (DEC-006) and DR-0058 (DEC-007). The next free numbers follow the contract's "highest in
the directory plus one", and every number 1 to 58 gets a file, so no index row says why a number
is empty.

### D2. Files, subjects and titles

The topic is the old file's slug without the series prefix: `dr-0019-visualization.md`,
`dr-0038-repo-ontology-and-projection-control-plane.md`,
`dr-0039-unified-subject-transition-kernel-and-docker-first-local-persistence.md`,
`dr-0042-open-spec-governance.md`, `dr-0043-architecture-tooling-likec4.md`,
`dr-0045-openspec-only-sdd-toolchain.md`,
`dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md`,
`dr-0047-whole-repo-structural-compression-and-reuse-first-execution.md`,
`dr-0048-single-command-plane-and-directive-driven-convergence.md`,
`dr-0055-architecture-tooling-structurizr.md`,
`dr-0056-superseded-sdd-tooling-selection.md`,
`dr-0057-enterprise-agentic-control-plane.md` and
`dr-0058-provider-boundary-and-single-master-enforcement.md`. `subject` is
`di-effect:decision:<topic>`. The old heading `# ADR-NNN: Title` or `# DEC-NNN: Title` becomes
`# DR-NNNN: Title` with the same title.

### D3. Relations

- `current_owner`: a record superseded by DR-0049 names what DR-0049 names,
  `../../.ethos/profile.toml` and `../../AGENTS.md`; DR-0019 names what DR-0018 names,
  `../../packages/di-effect-core/src/di_effect_core/graph/core.py` and `…/graph/stats.py`. This
  follows DR-0052, whose `current_owner` is its successor's.
- `superseded_by`, and `supersedes` on the successor: DR-0019 → DR-0018; DR-0038, DR-0039,
  DR-0042, DR-0043, DR-0045, DR-0046, DR-0047 and DR-0048 → DR-0049; DR-0055 → DR-0043;
  DR-0056 → DR-0045; DR-0057 and DR-0058 → DR-0046. DR-0018 and DR-0049 gain `supersedes`; the
  restored DR-0043, DR-0045 and DR-0046 carry it in their new front matter.
- `formerly`: the old identity (`ADR-019`, `ADR-038`, `ADR-039`, `DEC-001`, `DEC-003`, `DEC-008`,
  `DEC-009`, `DEC-010`, `DEC-011`, `DEC-002`, `DEC-005`, `DEC-006` and `DEC-007`).
- `restored_from`: `<commit>:<old path>`, the commit that last wrote the file before `6726a0f6a`
  and its path there, as DR-0052 writes `9a63f4e0b:docs/decisions/…`. `3bdc6e80e` for DR-0038,
  DR-0039, DR-0042, DR-0045, DR-0046, DR-0047, DR-0048, DR-0055, DR-0056, DR-0057 and DR-0058;
  `f8e230f3f` for DR-0019; `987f9783a` for DR-0043.
- `date`: the old front matter's `date`, the day of the decision.

### D4. The banner

One banner, the same text under the title and under each `##` heading:

`> Superseded by [DR-NNNN](dr-nnnn-topic.md) on YYYY-MM-DD. This record no longer governs.`

wrapped at 100 columns. The date is the successor's `date`: 2026-01-21 for DR-0019 (DR-0018),
2026-11-14 for the eight (DR-0049), 2026-03-08 for DR-0055 (DR-0043), 2026-03-21 for DR-0056
(DR-0045), and 2026-04-07 for DR-0057 and DR-0058 (DR-0046). `###` subheadings keep no banner:
the sections a record was written in are its `##` headings.

### D5. The body

The old sections stay as written. The status and date bullets come out: `Status`, `Superseded By`,
`Decision Date`, `Decision Change Date` and `Record Review Date`; the remaining bullets (`Decision
Makers`, `Priority`, `Decision Version`, `Supersedes`, `Scope`, `Constraints` and `Reference
map`) stay. DEC-010's fenced `text` block in `Related` becomes an inline code path, because a
record carries no code block and the validator refuses one.

### D6. Links

Relative paths are rebased to `docs/decisions/`: links to files that still exist point to their
new path (`../README.md`, `../packages/…`, `../openspec/…`); links to other records point to
their DR file (`dr-0002-effect-five-layer.md`, `dr-0020-enterprise-architecture.md`,
`dr-0038-…`, `dr-0043-…`, `dr-0045-…`, `dr-0046-…`, `dr-0055-…`); links to the removed series
indexes and READMEs point to `README.md` with the link text "Decision Records". A target removed
at `6726a0f6a` becomes plain text with the same words, because no path exists to repair it to and
the repository keeps no dead relative link in docs.

### D7. The index

`docs/decisions/README.md` keeps its front matter and its title `# Decision Records`, then a
`Purpose:` sentence, a `See also:` sentence naming the documentation contract that
`ethos status --json` lists as `docs/governance/docs-registry.md`, one table (`Record | Status |
Date`) with 58 rows — a linked `DR-NNNN: Title` in the first column, `Accepted` or `Superseded by
DR-NNNN` in the second, the record's `date` in the third — and the contract's legend line. No
rule text stays.

## Risks / Trade-offs

- The old bodies name `ADR-002`, `DEC-009` and the other old identities; they stay as written, and
  the `formerly` relation and the linked DR file carry the mapping.
- A link to a file removed at `6726a0f6a` loses its clickable form and keeps its words; the
  record's Evidence text still names the path.
- DR-0043, DR-0045 and DR-0046 were withdrawn by DR-0049 but each had replaced an earlier DEC; the
  restored DR-0055–DR-0058 point to them, so `supersedes` is set in that direction too.

## Verification

`ethos lane format --check` on every changed file; `openspec validate --strict`; the engine's
docs health report and `decision_record_gaps` report no gap; the full proof under beta.16.
