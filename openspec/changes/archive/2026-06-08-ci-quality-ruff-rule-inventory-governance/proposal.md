# Proposal: ci-quality-ruff-rule-inventory-governance-20260608

## Summary

Make Ruff rule posture visible in the repository quality-tooling inventory so selector coverage,
preview usage, formatter coupling, and per-file ignore growth are tracked by generated proof
artifacts.

---

## Why

Ruff already owns Python style linting and runs through pre-commit, strict audits, and policy gates.
The remaining gap is observability: quality inventory previously listed lint config files but did
not summarize which Ruff selectors are active, which selectors remain ignored, or how much per-file
ignore surface exists. That makes it harder to spot underused Ruff capability or drift between the
main Ruff profile and the strict audit profile.

---

## What Changes

- Parse Ruff posture from `pyproject.toml` and `.config/lint/python/ruff-strict.toml`.
- Add structured inventory fields for selected selectors, extended selectors, strict-profile
  selectors, ignored selectors, preview enablement, formatter/quote coupling, and per-file ignores.
- Render Ruff posture tables in the generated quality-tooling inventory Markdown artifact.
- Add unit coverage for Ruff posture collection and Markdown rendering.
- Document the generated Ruff posture inventory in the Python lint config README.
- Render protected agent-runtime path segments through a backend-neutral display token in the
  Markdown artifact while preserving exact Ruff configuration paths in structured inventory data.
- Format live `proof-lane-execution` Markdown reference definitions exposed by the closeout mdformat
  gate without changing rendered requirement behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=ruff-rule-posture-inventory; reuse=extend; change=quality-tooling
  inventory proof MUST expose Ruff selector, preview, formatter, and per-file ignore posture;
  facet:lifecycle=implementation,validation; facet:surface=cli,docs; facet:authority=repo-local

---

## Non-Goals

- Enabling additional Ruff selectors in blocking mode in this phase.
- Reducing existing per-file ignore entries.
- Replacing Ruff with another Python style lint runner.
