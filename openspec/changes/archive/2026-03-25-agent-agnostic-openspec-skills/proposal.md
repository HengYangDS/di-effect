# Proposal: Agent-Agnostic OpenSpec Skills

______________________________________________________________________

## Why

The repository currently mixes three different concerns into one workflow contract:
official OpenSpec CLI semantics, tracked repository guidance, and Codex-specific local
bridge state under `.codex/`. That coupling makes the workflow harder to reuse across
projects and incorrectly turns one backend-specific adapter into repository truth.

The same bias also leaks into defaults such as `codex-local` and
`var/reports/codex_session_handoffs`. As long as those names remain canonical, the
repository is not genuinely backend-neutral for Codex, OpenAI, or any future agent host.

______________________________________________________________________

## What Changes

In scope:

- replace Codex-specific OpenSpec workflow contracts with agent-agnostic tracked skills
  rooted under `skills/`;
- update live OpenSpec specs and repository docs so the canonical workflow depends on the
  official CLI plus tracked generic skills, not `.codex/`;
- add a repository check that prevents live workflow guidance from reintroducing
  `.codex/`, another backend-named root, or equivalent agent-root contracts;
- rename backend-biased runtime defaults such as `codex-local` and
  `codex_session_handoffs` to generic agent-neutral names.

Out of scope:

- changing archived historical records except where archive closeout rewrites them
  automatically;
- implementing vendor-specific adapters for Codex, OpenAI, or other backends;
- replacing the official OpenSpec CLI with a custom repository workflow engine.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agentic`: primary invariant=agent backends consume one tracked workflow contract without vendor-root lock-in; via=workflow-skills; change=replace Codex-specific OpenSpec bridge requirements with shared agent-agnostic skills and neutral runtime defaults
- `governance`: primary invariant=repository current truth stays on official OpenSpec CLI plus tracked repo guidance; via=spec-driven-process; change=forbid vendor-specific root bridge directories as normative workflow surfaces
- `quality`: primary invariant=quality gates enforce tracked workflow neutrality on live guidance surfaces; via=workflow-validation; change=add validation that blocks `.codex/`, another backend-named root, or vendor-specific OpenSpec bridge contracts from re-entering live guidance

______________________________________________________________________

## Impact

- Affected code/tests:

  - [skills/](../../../../skills)
  - [openspec/specs/](../../../specs)
  - [openspec/changes/README.md](../../README.md)
  - [docs/guides/reference/](../../../../docs/guides/reference)
  - [scripts/checks/](../../../../scripts/checks)
  - [scripts/run/run_agentic_workflow.py](../../../../scripts/run/run_agentic_workflow.py)
  - [scripts/maintenance/generate_handoff_recovery_contract.py](../../../../scripts/maintenance/generate_handoff_recovery_contract.py)
  - [tests/unit/scripts/](../../../../tests/unit/scripts)

- Interfaces, migrations, or operational risks:

  - maintainers may need to stop relying on local `.codex/` bridge files as the canonical
    workflow source;
  - handoff artifacts move to an agent-neutral root name, so path defaults and tests must
    stay synchronized.
