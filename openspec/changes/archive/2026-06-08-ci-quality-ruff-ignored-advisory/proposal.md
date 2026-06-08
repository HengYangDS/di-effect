# Proposal: ci-quality-ruff-ignored-advisory-20260608

## Summary

Add a dedicated strict-audit advisory lane for Ruff selectors that remain globally ignored in the
strict Ruff profile, so hidden lint debt is measured, summarized, budgeted, and cache-aware.

---

## Why

Standalone flake8 has already been retired in favor of Ruff. The remaining gap is that several Ruff
selectors are globally ignored because their current debt is too large for the blocking lane.
Without a separate advisory run that clears the configured ignore list, those selectors stay
invisible to CI and can regress without a budget signal.

---

## What Changes

- Add `ruff-ignored-advisory` to strict-audit policy modes.
- Run the mode through the canonical Ruff wrapper with a Ruff-native `lint.ignore = []` inline
  config override and policy-selected ignored selectors.
- Persist JSON diagnostics and deterministic summary artifacts for the ignored-selector advisory
  lane.
- Budget ignored-selector findings by total, Ruff rule, and path root from the current baseline.
- Include the new mode in strict-audit cache fingerprinting, repo-state reuse, and policy preflight
  artifact checks.
- Add focused tests for command assembly, cache inputs, policy loading, and preflight artifact
  requirements.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=ruff-ignored-advisory; reuse=extend; change=strict Ruff proof MUST
  expose globally ignored selectors through a non-blocking budgeted advisory lane;
  facet:lifecycle=implementation,validation; facet:surface=cli,ci; facet:authority=repo-local
- `proof-lane-execution`: subject=strict-audit-cache-reuse; reuse=extend; change=strict-audit cache
  reuse MUST include the new Ruff ignored-selector advisory mode;
  facet:lifecycle=implementation,validation; facet:surface=ci; facet:authority=repo-local

---

## Non-Goals

- Moving ignored selectors into the blocking Ruff lane in this phase.
- Removing existing Ruff ignores or rewriting the full debt baseline.
- Reintroducing standalone flake8 as a parallel lint authority.
