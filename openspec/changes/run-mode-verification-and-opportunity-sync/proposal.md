# Proposal: Run-Mode Verification and Opportunity Sync

## Summary

Validate the run-mode operational posture after P0 gate recovery by executing
the full opportunity sync pipeline and multi-agent coordination verification.

## Motivation

After the P0 gate recovery (664 uncommitted files cleared, policy gates restored),
the project needs to confirm that:

1. Opportunity sync can execute a real collect→score→select→sync→verify cycle
   through the control-plane provider.
1. Multi-agent coordination (Phase 1-3) works with shared state isolation.
1. Problem-triggered acceptance passes under the restored gate baseline.

## Scope

- Opportunity pipeline: refactor and skill channels via `sync_*_opportunity_tasks`.
- Agent coordination: heartbeat, claim, board, release lifecycle.
- Problem-triggered acceptance: `code_change` trigger validation.

## Modified Capabilities

- quality

## Impact

Quality assurance and governance tooling only. No changes to core framework
packages or runtime behavior.
