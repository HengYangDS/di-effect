# Proposal: py312-portability-import-typing-lane-removal

---

## Why

The active portability-import proof already rejects `typing_extensions` imports, but its runtime
model still carried the old typing-backport dependency lane: scan results returned
`uses_typing_extensions`, runtime collected package directories for a missing `typing-extensions`
dependency check, reports could render missing dependency sections, and cache fingerprints still
tracked package `pyproject.toml` files for that retired dependency decision.

That keeps the historical allow-lane alive as executable structure even though the current Python
3.12 policy is fail-closed. The gate should treat retired typing backports as direct import
violations only, with no dependency side channel.

---

## What Changes

In scope:

- Remove the portability-import scan side channel for `uses_typing_extensions`.
- Remove typing-backport dependency validation and missing-dependency reporting from the
  portability-import runtime.
- Stop including package `pyproject.toml` dependency metadata in portability-import cache
  fingerprints and preflight repo-state scope.
- Extend residue-boundary to reject active executable markers that recreate the retired
  typing-backport dependency lane.

Out of scope:

- Removing negative tests that prove `typing_extensions` imports fail closed.
- Changing the separate package dependency proof that owns direct third-party dependency metadata.
- Introducing a future typing-backport allowlist.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=portability-import-gate; reuse=extend; change=active import proof no
  longer models retired typing-backport dependency lanes; facet:surface=quality;
  facet:consumer=agent
- `proof-baseline`: subject=active-epoch-residue; reuse=extend; change=active source cannot
  reintroduce retired typing-backport executable lane markers; facet:surface=quality;
  facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.python_portability.imports`
  - `di_effect_tooling.repo.policy.contracts.imports.portability`
  - portability-import preflight cache-hit handling
  - residue-boundary governance proof

- Validation:

  - focused portability-import and residue-boundary tests
  - portability import proof gate
  - residue-boundary full-scope proof
  - retired-term proof
  - OpenSpec validation and archive layout checks
