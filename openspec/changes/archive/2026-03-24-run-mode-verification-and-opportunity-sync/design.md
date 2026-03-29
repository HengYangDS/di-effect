# Design: Run-Mode Verification and Opportunity Sync

---

## Context

This change spans three existing repository surfaces:

- opportunity synchronization through the control-plane provider,
- multi-agent coordination against the shared task board, and
- problem-triggered acceptance for the `code_change` trigger.

The goal is to verify the recovered run-mode posture without changing core runtime behavior or
inventing a parallel workflow.

---

## Decisions

1. Reuse the existing control-plane sync commands for refactor and skill opportunity lanes instead
   of introducing a new orchestration wrapper.

1. Reuse the existing multi-agent CLI lifecycle for heartbeat, claim, board rendering, and release
   checks instead of creating synthetic board fixtures.

1. Treat `run_problem_triggered_acceptance --trigger code_change` as the terminal evidence gate for
   this change because it composes doc checks and policy checks under the same run-mode contract.

1. Keep the OpenSpec delta confined to the `quality` capability because the change records
   verification evidence and guardrail behavior rather than new product/runtime semantics.

---

## Verification

- Run refactor and skill opportunity sync with `--work-provider control_plane --apply`.
- Run multi-agent verification flows and targeted agent tests.
- Run `python -m scripts.run.run_problem_triggered_acceptance --trigger code_change`.
