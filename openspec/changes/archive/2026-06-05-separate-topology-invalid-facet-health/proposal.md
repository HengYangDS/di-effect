# Proposal: separate-topology-invalid-facet-health

---

## Why

Routing summary JSON now separates active invalid facet entries from archived invalid facet
diagnostics, but topology health still reports one `resolution_issue_counts.invalid_facet_entries`
value. In the current repository that makes preserved archived diagnostics appear as active topology
health failures.

Topology health should match residual governance: active invalid facets are current repair pressure,
archived invalid facets are retained diagnostic inventory, and the total remains visible for
accounting.

---

## What Changes

In scope:

- Add active, archived, and total invalid-facet counters to topology health resolution issue counts.
- Render active invalid facet repair pressure separately from archived invalid facet diagnostics in
  routing Markdown.
- Preserve the existing topology health `invalid_facet_entries` key as total inventory.
- Add focused unit coverage for topology health JSON and Markdown rendering.

Out of scope:

- Rewriting archived proposal text.
- Changing route resolution.
- Changing profile-repair candidate scoring.
- Removing compatibility fields.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=topology-invalid-facet-health-counts; reuse=extend; change=topology
  health separates active invalid facet repair pressure from archived diagnostic inventory;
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

  - Routing JSON gains additive topology health fields.
  - Existing `topology_health.resolution_issue_counts.invalid_facet_entries` remains total
    inventory.
  - Markdown wording changes to avoid presenting archived diagnostics as active repair pressure.
