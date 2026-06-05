# Proposal: py312-portability-import-gate-cleanup

---

## Why

The active portability-import proof gate now owns Python 3.12 import governance, but several active
gate internals still used `compat_import` names and the fast-path automation profile still toggled
the retired `DI_EFFECT_COMPAT_IMPORTS_CACHE` variable. That keeps the old compatibility-era model in
the executable policy layer even after user-facing docs and runtime imports moved to Python 3.12.

The gate also accepted `typing_extensions` imports as long as no legacy dependency requirement was
active. Under the current epoch no future typing surface is admitted, so the proof should reject
`typing_extensions` imports directly instead of treating the backport as an allowed dependency lane.

---

## What Changes

In scope:

- Rename active policy target helpers and scope constants from `compat_import` to
  `portability_import`.
- Replace `DI_EFFECT_COMPAT_IMPORTS_CACHE` profile and fast-step overrides with
  `DI_EFFECT_PORTABILITY_IMPORTS_CACHE`.
- Make the portability-import proof reject `typing_extensions` imports by default.
- Keep historical archive records and negative-control tests intact.

Out of scope:

- Removing archive history that records earlier Python compatibility decisions.
- Removing negative tests and forbidden-marker fixtures that prove old residues are rejected.
- Introducing a future typing-backport allowlist; the Python 3.12 epoch admits no future typing
  surface in this change.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=portability-import-gate; reuse=extend; change=active import proof gate
  rejects retired typing backport imports and uses Python 3.12 portability naming;
  facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.policy.scope`
  - `di_effect_tooling.repo.python_portability.imports`
  - policy automation profile cache env overrides

- Validation:

  - focused portability-import tests
  - portability import proof gate
  - retired-term proof
  - OpenSpec validation
