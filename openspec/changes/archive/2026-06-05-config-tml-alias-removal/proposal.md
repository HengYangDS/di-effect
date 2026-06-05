# Proposal: config-tml-alias-removal

---

## Why

The repo has standardized tracked configuration and TOML fixtures on `.toml`, but active loaders
still accepted `.tml` as a TOML extension alias:

- `di_effect_tooling.config.files` registered `.tml` as an extra TOML loader.
- the data-map snapshot health override loader treated `.tml` as TOML.
- a positive unit test preserved `.tml` acceptance.

No tracked repo file uses `.tml`. Keeping the alias makes the historical extension variant an active
runtime surface instead of archive evidence. The loader boundary should accept canonical `.toml`
TOML inputs and reject `.tml` unless a future governed contract explicitly reintroduces it.

---

## What Changes

In scope:

- Remove `.tml` from the shared tooling config loader defaults.
- Remove `.tml` from the data-map health override TOML branch.
- Change `.tml` coverage from positive acceptance to rejection.
- Extend residue-boundary to reject active source that reintroduces the `.tml` config-extension
  alias.

Out of scope:

- Removing JSON machine mapping support from config loaders.
- Changing dotted section resolution for TOML tables or JSON machine mappings.
- Rewriting archived OpenSpec history or negative tests that preserve forbidden-surface evidence.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=canonical-config-loader-extensions; reuse=extend; change=config
  and data-map health override loaders accept canonical `.toml` TOML inputs without the retired
  `.tml` alias; facet:surface=quality; facet:consumer=agent
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  active `.tml` config-extension alias markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.config.files`
  - `di_effect_tooling.tools.data_map.generation.snapshot`
  - residue-boundary governance proof
  - focused config and data-map tests

- Validation:

  - focused config loader and residue-boundary tests
  - data-map generation tests
  - residue-boundary and retired-term governance proofs
  - OpenSpec validation and archive layout checks
