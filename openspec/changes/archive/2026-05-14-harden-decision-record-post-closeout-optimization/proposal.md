# Harden Decision Record Post-Closeout Optimization

## Summary

This change closes the remaining ADR/DEC post-closeout quality gap. The decision-record system
already has shared lifecycle, frontmatter, ledger, implementation-link, and generated-artifact
mechanisms. The remaining risk is second-order drift: active audit documents can contradict the
closeout state, existing primary records can keep older body-metadata order even when templates are
fixed, authoring commands can validate correctly but report too little precheck context, and the
generated graph can require reviewers to read a raw edge table for common questions.

## Why

The ADR/DEC mechanism must be faithful, expressive, and elegant:

- Faithful: active audit and closeout documents must agree with repository truth.
- Expressive: generated graph views should answer authority, package, process-surface, and
  supersession questions directly.
- Elegant: authoring command output should show what was prechecked and planned.

## What Changes

- Enforce canonical body metadata order on all primary ADR/DEC records, not only templates and newly
  authored updates.
- Normalize existing primary ADR/DEC records to that order without changing decision versions or
  semantic ledgers.
- Add decision-graph review lenses for authority family, packages, process surfaces, and
  supersession.
- Add precheck summaries and dry-run plan reporting to decision create/update/refresh flows.
- Make the family-symmetry gate reject stale audit/closeout contradictions.
- Convert closeout and audit docs from active backlog wording into factual post-closeout evidence.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-post-closeout-optimization; reuse=extend; change=ADR
  and DEC primary metadata checks, generated decision graph lenses, authoring precheck output, and
  governance closeout consistency checks MUST prevent second-order post-closeout drift;
  facet:lifecycle=validation,authoring; facet:surface=docs,cli; facet:authority=repo-local

## Evidence Plan

- Focused unit tests for create/update output, decision artifacts, metadata checks, and
  family-symmetry drift detection.
- ADR/DEC metadata, integrity, version guard, artifacts, code-link, and family-symmetry checks.
- DocOS registry/artifact, OpenSpec, format, type, repository quality, and diff checks.
