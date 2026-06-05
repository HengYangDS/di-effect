# Proposal: harness-reference-anchor-validation

---

## Why

External harness analogue rows now declare `repo_projection_refs`, but the current validator only
proves that an artifact path exists. A reference like `openspec/specs/foo.md#stale-anchor` can drift
while still passing the harness doctor, which weakens the evidence boundary that the mechanism
projection is meant to enforce.

This change makes repository projection refs stricter without broadening authority. Map-field refs
remain field-level pointers. Repository artifact refs may still point at files, and Markdown refs
that carry anchors must resolve to real headings in that Markdown file.

## What Changes

In scope:

- Add a failing test for stale Markdown anchors in external `repo_projection_refs`.
- Validate Markdown heading anchors for repository artifact projection refs.
- Reject anchors on non-Markdown projection artifacts.
- Update the agent-surface contract for anchor-resolved projection refs.

Out of scope:

- Fetching or validating external URLs.
- Requiring anchors for every projection ref.
- Generalizing all harness proof refs to the same anchor policy.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-reference-anchor-validation; reuse=extend;
  change=external harness projection refs that name Markdown anchors must resolve locally;
  facet:lifecycle=validation; facet:surface=docs,schema; facet:authority=repo-local

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/external_references.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_external_references.py
    ```

- Affected spec:

  - Path:

    ```text
    openspec/specs/agent-surface-contracts/spec.md
    ```
