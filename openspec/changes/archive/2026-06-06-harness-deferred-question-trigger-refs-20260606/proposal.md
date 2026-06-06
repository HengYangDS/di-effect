# Change: Harness Deferred Question Trigger Refs

---

## Why

Deferred maintenance questions kept their revisit condition as prose. That made future review
dependent on a reader interpreting `revisit_trigger` text instead of following a machine-readable
link back to the harness review triggers that reopen the question.

## What Changes

- Require deferred maintenance questions to carry non-empty `review_trigger_refs`.
- Validate each deferred maintenance-question review-trigger ref against declared review triggers.
- Project deferred review-trigger refs in JSON and human-readable harness status reports.
- Bind the real `generated-map-source` deferred question to the review triggers that cover new
  harness surfaces and harness-improvement claims.

## Non-Goals

- Do not require historical decided questions to gain review-trigger refs.
- Do not change the deferred question decision or convert it into open residue.
- Do not create a second lifecycle authority beside Tao or OpenSpec.
