# Design: Trust the Test's Own Mise Config

## Context

- The toolchain-setup gate runs `mise run --dry-run <task>` from the repository root, which the
  developer and the CI jobs trust. The test proves that the same command fails when the task's
  script cannot render.
- mise 2026.12.9 changed dry runs: in an untrusted project they now prompt for trust or fail,
  instead of trusting the project. Outside a terminal they fail, unless `MISE_YES=1` answers the
  prompt, which also writes the directory into the user's trust store.

## Goals / Non-Goals

Goal: the test checks the render failure again, on mise releases before and after 2026.12.9.

Non-goals: the gate's command and the repository's own trust, which are unchanged.

## Decisions

**D1. Trust the temporary directory through the environment, for this test only.** pytest's
`monkeypatch` adds the test's directory in front of `MISE_TRUSTED_CONFIG_PATHS`, separated by the
system's path separator, and restores the variable afterwards. The directory is added, not set
alone: when the tests run under the checkout, mise also reads the repository's config above the
directory, and a caller that trusts the checkout through this same variable must keep that trust.
`mise trust` or `MISE_YES=1` would also work, but each writes the user's trust store, which
outlives the test.

## Risks / Trade-offs

- If mise renamed the variable, the test would fail with the trust error again, which names the
  cause.

## Verification

- The test passes under mise 2026.12.9, inside and outside the checkout.
- The full proof of the archive head, which ETHOS requires before landing, passes.
