# Tasks: Govern output surfaces

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the change stays scoped to governed multi-line reports rather than all logging.
- [x] 0.2 Confirm no existing live capability owns the shared report-structure contract cleanly.
- [x] 0.3 Record the cross-surface design decisions and OpenSpec routing boundary.

______________________________________________________________________

## Implementation

- [x] 1.1 Add shared presentation helpers for title, summary, sections, rows, body text, and
  bullets.
- [x] 1.2 Update governed report callsites to emit shared `report_*` metadata from the same section
  payload used for human rendering.
- [x] 1.3 Extend targeted regression coverage for representative check, MCP, resource, doctor, and
  agent report surfaces.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted lint and unit validation for the changed output-governance surfaces.
- [x] 2.2 Run the fast changed-only policy lane with the OpenSpec delta in place.
- [x] 2.3 Align representative check-script regression assertions with the additive report metadata
  contract and rerun the affected test files, including output-contract proofs that now target the
  current section-governance execution surface and report-only checks such as lock marker
  validation, pyproject layout drift, doc/path governance checks, doc heading numbering and
  freshness governance, doc import-example governance, doc module-command governance, doc naming
  governance, native-markdown governance, redirect-mapping duplication governance, registry
  completeness governance, sidecar governance, active-doc spec-link governance, markdown format
  governance, markdown idempotence governance, markdown line-break governance, markdown math
  governance, markdown structure governance, mermaid label governance, guidelines-link governance,
  execution-boundary governance, ini-syntax governance, legacy-selector governance,
  backup-artifact governance, noncanonical-artifact-path governance, opaque-stage-marker
  governance, require-callable governance, test-layout governance, tools-state governance,
  var-layout governance, private-import boundary governance, CLI/promotion governance checks,
  agent backend contract enforcement, agentic runtime contract enforcement, compat public export
  governance, public import contract governance, and cross-platform compatibility checks.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge and synchronize the live capability spec.
