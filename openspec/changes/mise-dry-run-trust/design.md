# Design: Trust the Test's Own Mise Config

## Context

- The toolchain-setup gate runs `mise run --dry-run <task>` from the repository root, which the
  developer and the CI jobs trust. The test proves that the same command fails when the task's
  script cannot render.
- mise 2026.12.9 changed dry runs: in an untrusted project they now prompt for trust or fail,
  instead of trusting the project. Outside a terminal they fail.

## Goals / Non-Goals

Goal: the test checks the render failure again, on mise releases before and after 2026.12.9.

Non-goals: the gate's command and the repository's own trust, which are unchanged.

## Decisions

**D1. Trust the temporary directory through the environment, for this test only.** pytest's
`monkeypatch` sets `MISE_TRUSTED_CONFIG_PATHS` to the test's directory and restores it afterwards.
`mise trust` would also work, but it writes the user's trust store, which outlives the test.

## Risks / Trade-offs

- If mise renamed the variable, the test would fail with the trust error again, which names the
  cause.

## Verification

- The test passes under mise 2026.12.9, and the full proof passes.
