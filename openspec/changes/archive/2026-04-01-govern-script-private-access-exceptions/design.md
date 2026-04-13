# Design: govern-script-private-access-exceptions

______________________________________________________________________

## Context

`script_private_access` already behaves like a proof-governed exception system: it blocks new
private imports and fails stale allowlist residue. The remaining weakness is representational. The
policy stores exceptions as bare strings, so governance cannot prove who owns them or when they
must be reviewed.

The repository already has a stronger exception pattern in naming and compatibility-authority
policy surfaces: exceptions are structured, accountable, and validated against a renewal window.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make every script private-access exception explicit, owned, and reviewable.
- Reuse the existing review-window pattern already applied in other policy surfaces.
- Preserve checker behavior by flattening the structured exceptions back into the current pair set.

**Non-Goals:**

- Rework private-access detection rules.
- Introduce a second exception registry file for this policy surface.

______________________________________________________________________

## Decisions

- Keep `allowed_pairs` as the policy field name, but change its element shape from `list[str]` to
  `list[table]` so the file stays recognizable to maintainers.
- Add `[governance].review_window_days` to the policy and validate exception expiry during policy
  load.
- Export both structured exceptions and flattened pair values from the loader so existing checks can
  remain simple.

______________________________________________________________________

## Risks / Trade-offs

- Structured exceptions make the policy file more verbose.
  Mitigation: the surface already carries a small bounded inventory, and the additional metadata is
  the point of the hardening.

______________________________________________________________________

## Migration Plan

- Convert the existing tracked private-access pairs to structured entries in one change.
- Add a loader test that proves near-expiry exceptions fail before merge.
