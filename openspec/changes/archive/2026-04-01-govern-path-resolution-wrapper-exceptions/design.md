# Design: govern-path-resolution-wrapper-exceptions

______________________________________________________________________

## Context

`path_resolution_wrappers` already behaves like a proof-governed exception system: it blocks new
redundant passthrough wrappers and fails stale allowlist residue. The remaining weakness is
representational. The policy stores exceptions as bare strings, so governance cannot prove who owns
them or when they must be reviewed.

The repository already has a stronger exception pattern in naming, compatibility-authority, and
other policy surfaces: exceptions are structured, accountable, and validated against a renewal
window.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Make every path-resolution wrapper exception explicit, owned, and reviewable.
- Reuse the existing review-window pattern already applied in other policy surfaces.
- Preserve checker behavior by flattening the structured exceptions back into the current wrapper
  set.
- Keep the currently empty tracked exception inventory valid without inventing placeholder rows.

**Non-Goals:**

- Rework redundant-wrapper detection rules.
- Introduce a second exception registry file for this policy surface.

______________________________________________________________________

## Decisions

- Keep `allowed_wrappers` as the policy field name, but change its element shape from `list[str]`
  to `list[table]` so the file stays recognizable to maintainers.
- Add `[governance].review_window_days` to the policy and validate exception expiry during policy
  load.
- Export both structured exceptions and flattened wrapper values from the loader so existing checks
  can remain simple.

______________________________________________________________________

## Risks / Trade-offs

- Structured exceptions make the policy file more verbose when wrapper exceptions are introduced.
  Mitigation: the current inventory is empty, and the additional metadata is the point of the
  hardening when a future exception is added.

______________________________________________________________________

## Migration Plan

- Add governance configuration while keeping the empty tracked wrapper inventory valid.
- Add loader tests that prove one valid external exception can load and that near-expiry exceptions
  fail before merge.
