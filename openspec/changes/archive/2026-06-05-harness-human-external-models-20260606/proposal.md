# Proposal: Harness Human External Models

---

## Why

The harness status report already groups external mechanism facets, but the human output does not
show the source external reference rows themselves. That makes the core distinction too implicit:
OpenSpec upstream, GitHub Spec Kit, Superpowers, and MCP are harness evidence and comparison models,
not repository authority.

This change keeps the report derived and makes the external reference decision rows visible in the
human status surface.

---

## What Changes

In scope:

- Render external reference model rows in the human harness status report.
- Include each external reference id, observed date, observed pattern, repository decision,
  mechanism facets, and repo projection refs.
- Keep the JSON report schema unchanged.

Out of scope:

- Changing the harness map schema.
- Fetching or revalidating remote external references.
- Promoting external reference models into repository authority.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-human-external-models; reuse=extend; change=agent
  harness status human output renders external reference model evidence and repository decisions
  already present in the derived report payload; facet:surface=cli; facet:consumer=agent;
  facet:authority=repo-local; facet:lifecycle=runtime,validation

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

- Validation:

  - focused agent harness CLI tests
  - OpenSpec validation and archive
  - docs and policy gates
