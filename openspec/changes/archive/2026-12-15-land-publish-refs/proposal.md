# Proposal: Name Both Publication Refs

## Why

The delivery step says the main checkout's readiness names `dev` and `main`. The readiness run after
the closeout of the land-publish-and-retire Change named `dev` alone, and `main` went out because
the probe named it. A reader who follows the step as written publishes one ref and leaves the
default branch behind.

## What Changes

- The step says which ref readiness prints and which one the caller names, instead of claiming that
  one call prints both.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- `CONTRIBUTING.md` only. No code, setting, accepted requirement or generated file changes.
