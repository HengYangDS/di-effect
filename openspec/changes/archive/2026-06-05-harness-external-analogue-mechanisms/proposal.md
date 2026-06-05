# Proposal: harness-external-analogue-mechanisms

---

## Why

The harness map already lists OpenSpec upstream, GitHub Spec Kit, Superpowers, and MCP as external
reference models. That closes the narrow mistake of treating them as out-of-scope tooling, but it
still leaves an important gap: the map records their names and observed patterns without declaring
which mechanism each reference contributes to the repository harness model.

This change makes the absorption explicit. External analogues remain non-authoritative evidence, but
each row must now name bounded mechanism facets and repo-local projection refs. That preserves the
first-principles distinction: external systems can reveal harness mechanisms, while repository truth
must be projected through tracked local surfaces.

---

## What Changes

In scope:

- Require external harness reference rows to carry `mechanism_facets`.
- Require external harness reference rows to carry repo-local `repo_projection_refs`.
- Project external reference mechanism rows through the JSON status report.
- Update the real harness map and dossier with mechanism facets for OpenSpec, Spec Kit, Superpowers,
  and MCP.

Out of scope:

- Importing external workflow phase gates as repository authority.
- Fetching remote references during local validation.
- Creating a new harness ontology or lifecycle root.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-external-analogue-mechanisms; reuse=extend;
  change=external harness analogues carry bounded mechanism facets and repo-local projection refs

---

## Impact

- Affected map and dossier:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/external_references.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/row_content.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_external_references.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```
