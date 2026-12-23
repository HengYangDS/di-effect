# Design: Canonical State In The Document Metadata

## Context

The document metadata of each `docs/` page carries a `state` field. ETHOS 0.2.0's paradigm check
accepts `canonical` and reports the departed values `active`, `experimental` and `planned` as
`repository_paradigm_document_state_departed`. The product's `ethos lane repair-paradigm` command
previews a repair plan for each reported gap. Its `--apply` takes the plan through patch
admission, which requires each changed file's references to be declared at the baseline; three
release notes in the plan name `pip`, which the baseline does not declare, so the product refuses
the whole plan.

## Goals / Non-Goals

### Goals

- The 62 reported pages that the patch admission does not refuse carry `state: canonical`, with
  no other change to the page.

### Non-Goals

- Any edit to the three release notes that name `pip`; the owner decides those.
- Rewriting any page body, including pages that discuss their own status in prose.
- The 376 report-only findings from the same preview.

## Decisions

### D1. The preview owns the plan; the edit is ordinary

The preview is the authority for each path and its new line. After a passing path prewrite for
the 65 planned paths and this Change, the 62 admitted lines are written as the plan's diff
holds. The product's `--apply` is not used because its patch admission refuses the whole plan on
three pages outside this Change's scope.

### D2. Bodies stay as written

The check reports a front matter value; the prose is the author's. Pages whose only expression
of an unsettled status was the front matter value are named to the owner instead of rewritten.

## Risks / Trade-offs

- `canonical` states the page is settled; a page that was only marked `experimental` in its
  front matter may read stronger than intended. Such pages are reported.
- Three pages keep a departed `state` until the owner decides, so the paradigm check still
  reports three gaps after this Change.
