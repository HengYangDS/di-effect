# Proposal: work-tracking-mcp-auth-fallback-removal

---

## Why

Work-tracking env loading now resolves provider values from the process environment plus the
selected env-file overlay. The old MCP auth-token fallback option remained as a no-op CLI and
runtime parameter across provider status, projection, reconciliation, control-plane lock, and
problem-triggered acceptance surfaces.

Keeping that no-op made a retired migration path look like an active runtime choice. It also kept
profile defaults, report inputs, and root command wiring coupled to a behavior the env loader no
longer performs.

---

## What Changes

In scope:

- Remove the retired MCP auth-token fallback option from work-tracking command surfaces.
- Remove the dead runtime parameter from work-tracking env helpers and provider readiness calls.
- Remove the profile default and report input field that preserved the retired control.
- Remove active migration-guide wording that carried the retired flag forward.
- Extend residue-boundary to reject the retired flags, helper name, and runtime parameter marker.

Out of scope:

- Changing `--env-file` or `--no-env-file` overlay behavior.
- Rewriting archived OpenSpec history that records the earlier fallback contract.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=work-tracking-env-overlay; reuse=extend; change=provider env
  resolution derives values only from process env and env-file overlays without MCP auth-token
  fallback controls; facet:surface=cli; facet:lifecycle=validation
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  active MCP auth-token fallback flags, helper names, and runtime parameter markers;
  facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.work_tracking.runtime.env`
  - `di_effect_tooling.work_tracking.runtime.status`
  - work-tracking provider-status, projection, and reconciliation CLI surfaces
  - work-tracking control-plane-lock CLI/runtime surfaces
  - problem-triggered acceptance workflow control and profile defaults
  - root control-plane project command wiring
  - residue-boundary governance proof
  - focused work-tracking, canonical help, and residue-boundary tests

- Validation:

  - focused work-tracking runtime and help tests
  - residue-boundary and retired-term governance proofs
  - OpenSpec validation and archive layout checks
