# Proposal: Run-Mode Verification and Opportunity Sync

______________________________________________________________________

## Why

Validate the run-mode operational posture after P0 gate recovery by executing
the full opportunity sync pipeline and multi-agent coordination verification.

______________________________________________________________________

## What Changes

In scope:

- opportunity pipeline verification for the refactor and skill channels via `sync_*_opportunity_tasks`;
- multi-agent coordination checks for heartbeat, claim, board, and release lifecycle;
- problem-triggered acceptance verification for the `code_change` trigger.

Out of scope:

- changes to core framework packages or runtime behavior;
- introducing new OpenSpec capabilities.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `quality`: record and verify the remaining run-mode evidence for opportunity sync and problem-triggered acceptance.

______________________________________________________________________

## Impact

- Affected systems: quality assurance and governance tooling only.
- Evidence focus: opportunity sync execution, multi-agent coordination, and problem-triggered acceptance.
