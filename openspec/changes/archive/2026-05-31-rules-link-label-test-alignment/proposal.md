# Proposal: Rules Link Label Test Alignment

---

## Why

Align the full-suite agent guide contract defaults test with the canonical link-label rows
introduced by the rules guideline link authority convergence batch. The canonical role label for
`system/tao.md` is now `Tao source text`, but the full Python portability suite still asserted the
pre-convergence `Tao` path label in `test_agent_guide_contract_policy.py`. Focused guide and
reference-label tests passed, while remote portability lanes caught the stale default-loading
assertion.

---

## What Changes

In scope:

- Update the guide contract default-loading test expectation for root rules and agent guide rows.
- Record the test coverage expectation in the agent surface contract.

Out of scope:

- Changing canonical label policy.
- Changing rendered docs or host projections.
- Changing runtime or portability lane semantics.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=canonical-path-label-test-coverage; reuse=extend; change=guide
  contract default-loading tests assert the configured canonical path-label rows so stale
  pre-convergence labels fail in portability lanes.

---
