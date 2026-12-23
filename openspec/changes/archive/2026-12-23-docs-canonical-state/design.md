# Design: Canonical State In The Document Metadata

## Context

The document metadata of each `docs/` page carries a `state` field. ETHOS 0.2.0's paradigm check
accepts `canonical` and reports the departed values `active`, `experimental` and `planned` as
`repository_paradigm_document_state_departed`. The product's `ethos lane repair-paradigm` command
previews a repair plan for each reported gap. Its `--apply` takes the plan through patch
admission, which requires each changed file's references to be declared at the baseline; three
release notes in the plan (`docs/reference/release/release-notes-v0.3.1.md`, `v0.4.0.md`,
`v0.5.0.md`) name `pip` in their bodies, and this repository does not declare `pip`, so the
product refuses the whole plan. The admission is intended design.

## Goals / Non-Goals

### Goals

- All 65 reported pages carry `state: canonical`, with no other change to the page.

### Non-Goals

- Declaring `pip` or any other tool reference.
- Rewriting any page body, including pages that discuss their own status in prose.
- The 376 report-only findings from the same preview.

## Decisions

### D1. The preview owns the plan; the edit is ordinary

The preview is the authority for each path and its new line. After a passing path prewrite for
the 65 planned paths and this Change, each state line is written as the plan's diff holds. The
product's `--apply` is not used because its patch admission refuses the plan on the three
release-notes pages, and the owner chose not to add a `pip` declaration; ordinary edit is the
documented route and the commit hook and full proof still judge the result.

### D2. Bodies stay as written

The check reports a front matter value; the prose is the author's. Pages whose only expression
of an unsettled status was the front matter value are named to the owner instead of rewritten.

## Risks / Trade-offs

- `canonical` states the page is settled, while six pages state a weaker status in their
  bodies: four keep `**Status**: Candidate` (`docs/research/check-and-suite-time.md`,
  `docs/research/dolphindb-evaluation.md`, `docs/research/platform-governance-patterns.md`,
  `docs/research/ruling-and-code-differences.md`) and two say `Promoted in part`
  (`docs/research/data-platform-companion-services.md`, `docs/research/dolphindb-ecosystem.md`).
  Their bodies are not rewritten here; the mismatch stays for the owner to revisit.
- The three release-notes pages keep their `python -m pip install` examples and gain no
  declaration; a later check that re-evaluates their references may report them again.
