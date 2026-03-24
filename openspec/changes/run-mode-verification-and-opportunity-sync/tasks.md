# Tasks: Run-Mode Verification and Opportunity Sync

______________________________________________________________________

## Status

- State: blocked
- Progress: 5/6 completed
- Last Updated: 2026-03-24
- Blocker: `run_problem_triggered_acceptance --trigger code_change` is currently blocked by unrelated markdown formatting and structure issues outside this change scope.
- Note: `openspec list` still reports `in-progress` because the CLI derives status from task checkboxes, not from this advisory status block.

______________________________________________________________________

## 1. Opportunity Sync Verification

- [x] 1.1 Execute refactor opportunity sync via control-plane provider with --apply.
- [x] 1.2 Execute skill evolution sync via control-plane provider with --apply.
- [x] 1.3 Confirm all sync actions report status=created with exit_code=0.

______________________________________________________________________

## 2. Multi-Agent Coordination Verification

- [x] 2.1 Verify dual-agent heartbeat, claim, board render, and release lifecycle.
- [x] 2.2 Run agent unit tests (test_agents_commands, test_agents_core, test_agents_cli).

______________________________________________________________________

## 3. Gate Verification

- [ ] 3.1 Confirm problem-triggered acceptance passes for code_change trigger.
