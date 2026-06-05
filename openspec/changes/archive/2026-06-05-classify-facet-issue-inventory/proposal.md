# Proposal: classify-facet-issue-inventory

---

## Why

Routing summary, topology health, and residual governance now separate active invalid facet repair
pressure from archived invalid facet diagnostics. The detailed `facet_issues` list still appears as
a generic issue section in Markdown and has no adjacent machine-readable inventory metadata.

That leaves the detailed inventory one step behind the summary surfaces: archived diagnostics are
listed correctly with `state=archived`, but the section label and payload shape do not make the
active/archive lifecycle boundary obvious.

---

## What Changes

In scope:

- Add routing JSON `facet_issue_inventory` metadata with active, archived, and total counts.
- Keep `facet_issues` as the compatibility detail list.
- Rename the Markdown section to invalid facet metadata inventory.
- Render active invalid facet entries as repair pressure and archived invalid facet entries as
  diagnostic inventory.
- Add focused unit coverage for JSON shape and Markdown rendering.

Out of scope:

- Rewriting archived proposal text.
- Changing facet validation rules.
- Changing route resolution.
- Removing compatibility fields.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=facet-issue-inventory-lifecycle; reuse=extend; change=routing
  artifacts classify detailed invalid facet metadata inventory by active and archived lifecycle
  state; facet:lifecycle=validation,runtime; facet:surface=cli,schema; facet:authority=repo-local;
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

  - Routing JSON gains additive `facet_issue_inventory` metadata.
  - `facet_issues` remains present as the detailed compatibility list.
  - Markdown wording changes from generic issue labeling to explicit lifecycle inventory labeling.
