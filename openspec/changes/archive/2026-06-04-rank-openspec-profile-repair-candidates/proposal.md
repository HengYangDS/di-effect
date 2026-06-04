# Proposal: rank-openspec-profile-repair-candidates

---

## Why

Facet pressure is now visible, but the raw evidence is still too broad for routine maintenance.
Repeated valid-but-unprofiled facet usage can indicate that a capability-local profile needs a
decision axis or recommended facet update. A declared facet axis with no proposal usage can indicate
registry review. Operators need those next-step candidates without turning facets into ownership
truth.

---

## What Changes

In scope:

- Add derived profile-repair candidates to OpenSpec routing-signal snapshots.
- Classify candidates by advisory action, target surface, priority, entry counts, active counts, and
  proposal paths.
- Render a bounded candidate table in routing-signal Markdown while keeping full candidate evidence
  in JSON.
- Preserve direct capability ownership and existing facet-pressure evidence fields.

Out of scope:

- Automatically editing capability profiles or the dynamic facet registry.
- Introducing a central facet-capability ownership matrix.
- Making facet pressure a validation failure.
- Rewriting archived proposal metadata.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `taxonomy-governance`: subject=openspec-profile-repair-advisory-model; reuse=extend;
  change=taxonomy governance must treat profile repair candidates as derived advisory maintenance
  evidence that never creates facet-owned capability truth; facet:lifecycle=validation;
  facet:surface=schema,docs; facet:authority=repo-local
- `openspec-validation`: subject=openspec-routing-profile-repair-candidates; reuse=extend;
  change=routing signals must publish prioritized profile repair candidates derived from facet
  pressure while preserving full JSON evidence and bounded Markdown review output;
  facet:lifecycle=validation; facet:surface=cli,schema,docs; facet:authority=repo-local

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
  - Existing routing-signal fields remain compatible.
  - Markdown output becomes more actionable without becoming a gate.
