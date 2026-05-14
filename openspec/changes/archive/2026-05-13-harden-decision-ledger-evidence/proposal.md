# Proposal: Harden Decision Ledger Evidence

---

## Why

ADR and DEC records now use one semantic `Decision Change Ledger`, but historical rows still allowed
generic evidence text such as `Decision body`. That phrasing states where evidence might exist
without naming the concrete support. It weakens the ledger's role: reviewers cannot distinguish a
real body section, spec, proof, registry, or review artifact from an unverified placeholder.

The update command already rejects generic evidence for new rows. The remaining gap is historical
governance: metadata gates must reject the same weak tokens in every primary ADR/DEC record, and the
templates and operating guidance must stop teaching authors to copy invalid evidence.

---

## What Changes

In scope:

- Share one ledger-quality classifier between the decision update runtime and ADR/DEC metadata
  checks.
- Reject generic historical evidence such as `Decision body`, `test`, `unit test`, `todo`, `-`, and
  `Automated metadata update.` during primary decision-record validation.
- Replace existing ADR/DEC ledger rows that used `Decision body` with concrete body-section or
  frontmatter/ledger evidence references.
- Update ADR/DEC templates, README checklists, and the operating model so examples are valid.

Out of scope:

- Inferring or rewriting decision rationale beyond the ledger evidence cell.
- Replacing the existing decision-record family split between ADR and DEC.
- Adding a new decision update workflow.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-ledger-evidence; reuse=extend; change=decision record
  metadata gates MUST reject generic Decision Change Ledger evidence in existing ADR/DEC records
  using the same evidence-quality classifier as the decision update runtime;
  facet:lifecycle=validation; facet:surface=docs,cli; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Evidence Plan

- Unit coverage for historical ledger generic-evidence rejection.
- Existing decision update tests proving the shared classifier still rejects generic new-row
  evidence.
- ADR/DEC metadata, integrity, generated artifact, OpenSpec, Markdown, formatter, linter, and type
  gates before local closeout.
