# Proposal: runbook-cli-inventory-parser-fix-20260608

## Summary

Keep runbook CLI inventory parsing compatible with both generated marker blocks and curated
single-table fixtures used by proof tests.

---

## Problem

The runbook inventory parser only accepted content wrapped in `CLI-INVENTORY` markers. Changed-test
publication proof still exercises a curated markdown table without those markers, so protected
branch publication fails before reaching remote CI.

---

## Scope

- Parse the marked generated inventory block when markers are present.
- Parse markerless markdown table rows for curated inventory fixtures.
- Keep malformed half-marked inventory content fail-closed.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=runbook-cli-inventory-parser-fix-20260608; reuse=extend; change=the
  runbook CLI inventory parser accepts markerless curated markdown tables while preserving generated
  marker-block authority; facet:lifecycle=validation; facet:surface=docs,cli;
  facet:authority=repo-local; facet:support_status=current-lts.

---

## Non-Goals

- Regenerating the runbook inventory projection.
- Changing public command inventory semantics.
