# Proposal: docos-semantic-audit-automation-20260608

## Summary

Promote the one-time DocOS semantic audit dossier into a repeatable governance report/check that
summarizes registry, relation, freshness, uniqueness, and archive-candidate facts without becoming a
new authority surface.

---

## Why

The semantic audit dossier proved the current documentation system has no hidden cleanup backlog,
but manual dossiers stale quickly. DocOS needs a repeatable view that lets maintainers re-run the
same fact synthesis after docs movement, registry edits, or planning cleanup. The report should keep
the registry, fact ledger, freshness runtime, and relation-integrity check as source surfaces.

---

## What Changes

- Add a reusable DocOS semantic audit report builder under the existing DocOS reporting package.
- Expose the report through `di-effect docs check governance semantic-audit` as a read-only check.
- Reuse the existing freshness runtime through a small public collector instead of copying freshness
  rules.
- Add focused tests for payload synthesis, report rendering, and check dispatch.
- Repair verification-exposed Temporal compose image drift against the existing Temporal runtime
  governance policy.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=docos-semantic-audit-automation; reuse=extend; change=DocOS semantic
  audit evidence becomes a repeatable derived governance report/check over existing registry,
  fact-ledger, freshness, uniqueness, and relation facts; facet:lifecycle=validation;
  facet:surface=docs,cli,schema; facet:authority=repo-local

---

## Non-Goals

- Adding a new DocOS authority layer.
- Moving documentation files.
- Making semantic audit output a tracked SSOT artifact.
- Replacing registry validation, relation integrity, freshness, or fact-ledger ownership.
- Changing Temporal runtime semantics beyond restoring the policy-declared image version.
