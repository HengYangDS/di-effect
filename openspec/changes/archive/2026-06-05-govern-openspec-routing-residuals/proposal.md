# Proposal: govern-openspec-routing-residuals

---

## Why

OpenSpec profile repair is clean: routing resolves every scanned entry, profile-repair candidates
are zero, and warnings are zero. The remaining routing residuals are not profile gaps:

- invalid facet metadata appears in archived proposal history;
- a small set of live capabilities has no scanned proposal history.

These residuals need explicit governance semantics. Archived proposal text remains frozen evidence,
and no-history live capabilities are adoption signals, not routing failures.

---

## What Changes

In scope:

- Add a `residual_governance` block to routing-signal JSON.
- Render residual governance in routing-signal Markdown.
- Specify that archived invalid facet metadata is preserved as diagnostic evidence.
- Specify that no-history live capabilities are adoption signals separate from profile repair.
- Update the profile-repair guide with the residual boundary.

Out of scope:

- Rewriting archived proposals.
- Editing the dynamic facet registry.
- Creating a new capability owner or central facet ownership matrix.
- Changing profile-repair candidate scoring.
- Publishing a `task/*` branch remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=routing-residual-governance-payload; reuse=extend;
  change=routing-signal artifacts publish residual governance for archived invalid facets and
  no-history live capability adoption signals; facet:lifecycle=validation,runtime;
  facet:surface=cli,schema; facet:authority=repo-local; facet:consumer=human,agent
- `taxonomy-governance`: subject=openspec-routing-residual-boundaries; reuse=extend; change=taxonomy
  distinguishes frozen archive facet diagnostics and no-history live capabilities from profile
  repair candidates; facet:lifecycle=authoring,validation; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=human,agent

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/snapshot/build.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/routing/rendering/markdown.py
    ```

- Affected docs and specs:

  - `docs/guides/reference/openspec-profile-repair.md`
  - `openspec/specs/openspec-validation/spec.md`
  - `openspec/specs/taxonomy-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - Routing JSON gains an additive `residual_governance` object.
  - Markdown gains an additive residual section.
  - Existing routing, profile-repair, and OpenSpec validation outcomes stay unchanged.
