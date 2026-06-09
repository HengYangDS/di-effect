# Proposal: Strict Branch Push Runtime Policy

## Why

The strict branch publication lane found that accepted ADR runtime guidance had been moved to
`docs/decisions/adr/accepted/`, while the CI runtime policy still recognized only the historical
`docs/adr/accepted/` path when enforcing Python portability authority references.

This left relocated ADR compatibility guidance outside the authority check during strict push proof,
even though the active runtime guidance glob already includes the canonical decision ADR surface.

## What Changes

- Recognize canonical accepted decision ADRs under `docs/decisions/adr/accepted/` in the accepted
  ADR runtime authority check.
- Keep the historical `docs/adr/accepted/` path governed by the same rule.
- Cover both paths in the runtime policy unit test.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=accepted-adr-runtime-guidance-path; reuse=extend; change=CI runtime
  policy must require Python compatibility guidance in canonical accepted decision ADRs to reference
  the Python portability authority while preserving the same check for the historical accepted ADR
  path; facet:surface=cli; facet:lifecycle=validation; facet:authority=repo-local

## Non-Goals

- No change to ADR content, ADR lifecycle, or DocOS document layout.
- No new runtime authority file.
- No relaxed strict-push or hook behavior.

## Impact

- Strict branch publication can validate relocated accepted ADR runtime guidance without bypassing
  policy hooks.
