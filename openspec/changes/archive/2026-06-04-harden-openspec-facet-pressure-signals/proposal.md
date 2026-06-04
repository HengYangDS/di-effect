# Proposal: harden-openspec-facet-pressure-signals

---

## Why

OpenSpec route ownership is resolving cleanly, but facet pressure is still too coarse to guide
repair. Existing routing signals can show invalid historical facet metadata and unused live
capabilities, but they do not distinguish valid facet usage that is outside a capability profile's
declared decision axes or recommended facet values.

That makes facet "coverage" feel like an ownership gap even when the direct capability owner is
correct. The repair should keep facets as derived context while making profile drift and repeated
facet pressure visible.

---

## What Changes

In scope:

- Add advisory facet-pressure diagnostics to OpenSpec routing-signal snapshots and Markdown output.
- Report valid facet usage that is not declared as a capability decision axis.
- Report valid facet usage whose value is not recommended by the capability profile.
- Keep no-history and unused facet-axis signals visible as topology review inputs.
- Add focused unit coverage for the new routing-signal payload and renderer output.

Out of scope:

- Replacing the direct capability owner model.
- Adding a capability owner for facet-only variation.
- Rewriting archived proposal text to current facet names.
- Making every facet axis or value mandatory on active proposal bullets.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-facet-pressure-taxonomy; reuse=extend; change=taxonomy
  health must treat valid-but-unprofiled facet pressure as derived review evidence rather than owner
  truth; facet:lifecycle=validation; facet:surface=schema,docs; facet:authority=repo-local
- `openspec-validation`: subject=openspec-routing-signal-facet-pressure; reuse=extend;
  change=routing signal generation must publish facet recommendation and decision-axis drift
  diagnostics from live capability profiles; facet:lifecycle=validation;
  facet:surface=cli,schema,docs; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/snapshot/build.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/rendering/markdown.py
    ```

  - `tests/unit/di_effect_tooling/repo/openspec_change/routing/snapshot/test_build.py`
  - `tests/unit/di_effect_tooling/repo/openspec_change/routing/rendering/test_markdown.py`
  - `openspec/specs/taxonomy-governance/spec.md`
  - `openspec/specs/openspec-validation/spec.md`

- Interfaces, migrations, or operational risks:

  - `di-effect repo openspec routing-signals` gains additive JSON and Markdown fields.
  - Existing consumers of current fields remain compatible.
  - Generated routing evidence may newly surface profile drift that was previously invisible.
