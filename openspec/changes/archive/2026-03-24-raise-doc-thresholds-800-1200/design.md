# Design: Raise doc thresholds 800-1200

---

## Context

Current documentation size thresholds emit too much soft-limit noise for the present document set. The quality lane needs room for larger structured docs without giving up a hard stop for genuinely oversized files.

---

## Goals / Non-Goals

**Goals:**

- Raise the soft and hard documentation thresholds from 600 or 900 to 800 or 1200.
- Keep the change limited to policy defaults and matching tests.
- Preserve a hard governance cap for oversized docs.

**Non-Goals:**

- Change code module size thresholds.
- Expand exemption lists.
- Start a doc split or rebalancing campaign.

---

## Decisions

- Update the tracked policy defaults in `doc_size.toml` and `doc_metrics.toml` together so the quality lane has one consistent threshold contract.
- Refresh the tests that assert the default values instead of weakening or bypassing them.
- Validate the new thresholds with focused unit tests and the doc size check.

---

## Risks / Trade-offs

- [Risk] Higher thresholds can hide documents that should be split. -> Mitigation: keep the hard cap and monitor for future doc-balance work separately.
- [Risk] Updating only one policy source would create drift. -> Mitigation: change both TOML defaults and the paired tests in the same patch.

---

## Migration Plan

1. Update the policy TOML defaults to 800 or 1200.
1. Refresh the tests that assert those defaults.
1. Re-run doc size validation to confirm the new contract.
