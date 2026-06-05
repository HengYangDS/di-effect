# Proposal: workflow-runtime-noop-provider-removal

---

## Why

Agentic workflow runtime resolution still admitted a `noop` runtime provider and silently selected
it when a work provider had no native runtime. That preserved a historical degradation path as
active execution behavior and let workflow steps succeed by running provider-status help commands
instead of failing on unsupported runtime authority.

---

## What Changes

In scope:

- Remove the `noop` runtime provider from workflow runtime resolution and planning registries.
- Make unsupported work-provider runtime resolution fail closed unless a supported runtime override
  is supplied.
- Update workflow runtime tests and summary fixtures to use explicit supported runtime providers.
- Extend residue-boundary for retired workflow runtime no-op provider markers.
- Replace active blueprint wording that advertised no-op fallback.

Out of scope:

- Removing ordinary no-op concepts from unrelated core, data, or test helper code.
- Changing supported `control_plane`, `gitlab`, or `youtrack` runtime command builders.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agentic-workflow-runtime-provider; reuse=extend; change=runtime
  provider resolution fails closed instead of routing unsupported work providers to a no-op runtime;
  facet:surface=cli; facet:lifecycle=validation
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  retired workflow runtime no-op provider markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.workflow.execution.runtime.provider`
  - `di_effect_tooling.workflow.execution.planning.commands`
  - workflow runtime, planning, summary, and residue-boundary tests
  - active blueprint and OpenSpec governance evidence

- Validation:

  - focused workflow runtime/planning tests
  - residue-boundary governance proof
  - OpenSpec validation and live-spec-diff checks
