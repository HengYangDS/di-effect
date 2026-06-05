# Proposal: separate-invalid-facet-summary-counts

---

## Why

Routing residual governance already separates archived invalid facet metadata from active invalid
facet metadata, but the routing summary publishes only one `invalid_facet_entries` count. That makes
preserved archive diagnostics look like active facet defects in top-level JSON and Markdown.

The summary should expose the same lifecycle boundary as residual governance: active invalid facet
entries are actionable repair pressure, archived invalid facet entries are preserved diagnostic
history, and the total remains available for inventory.

---

## What Changes

In scope:

- Add active, archived, and total invalid-facet counters to routing-signal summary JSON.
- Render active and archived invalid-facet counters in the routing Markdown header.
- Preserve the existing `invalid_facet_entries` field as the total count for additive
  compatibility.
- Add focused unit coverage for snapshot summary and Markdown rendering.

Out of scope:

- Rewriting archived proposal text.
- Changing dynamic facet registry contents.
- Changing route resolution or profile-repair candidate scoring.
- Removing the compatibility `invalid_facet_entries` summary field.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=routing-invalid-facet-summary-counts; reuse=extend;
  change=routing-signal summary separates active, archived, and total invalid facet counts;
  facet:lifecycle=validation,runtime; facet:surface=cli,schema; facet:authority=repo-local;
  facet:consumer=human,agent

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

  - `openspec/specs/openspec-validation/spec.md`

- Interfaces, migrations, or operational risks:

  - Routing JSON gains additive summary fields.
  - Routing Markdown header labels active and archived invalid-facet counts separately.
  - Existing total count field remains present for consumers that already read it.
