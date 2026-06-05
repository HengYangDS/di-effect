# Proposal: adopt-openspec-no-history-capabilities

---

## Why

OpenSpec routing and profile repair are clean: all scanned proposal routes resolve, profile-repair
candidates are zero, warnings are zero, and active invalid facet entries are zero. The remaining
live-capability adoption signal identifies three live specs that have no scanned proposal history:

- `evidence-thresholds`
- `mcp-bridge-contracts`
- `official-surface-reuse`

These capabilities already have live specs and capability-local profiles. The correct repair is a
real OpenSpec adoption change that adds useful capability-local requirements, then lets archive
history record the route naturally.

---

## What Changes

In scope:

- Add adoption requirements to the three no-history live capabilities.
- Keep each requirement within the capability owner object and primary invariant.
- Use only facet axes and values already recommended by each capability profile.
- Refresh routing/profile artifacts and verify the no-history adoption signal clears.

Out of scope:

- Rewriting archived proposal history.
- Editing the dynamic facet registry.
- Editing capability profile metadata.
- Creating new capabilities or aliases.
- Publishing a `task/*` branch remotely.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `evidence-thresholds`: subject=no-history-evidence-threshold-adoption; reuse=extend;
  change=evidence threshold adoption requires retained artifacts to explain threshold verdicts;
  facet:lifecycle=validation; facet:surface=docs; facet:execution=host; facet:consumer=human;
  facet:authority=repo-local
- `mcp-bridge-contracts`: subject=no-history-mcp-bridge-adoption; reuse=extend; change=MCP bridge
  adoption evidence must stay tied to real delegated bridge invocations; facet:lifecycle=validation;
  facet:surface=mcp; facet:execution=host; facet:consumer=agent; facet:authority=repo-local
- `official-surface-reuse`: subject=no-history-official-surface-adoption; reuse=extend;
  change=official surface adoption evidence must prove repo-local helpers remain additive to
  official OpenSpec semantics; facet:lifecycle=validation; facet:surface=cli; facet:consumer=human;
  facet:authority=official

---

## Impact

- Affected specs:

  - `openspec/specs/evidence-thresholds/spec.md`
  - `openspec/specs/mcp-bridge-contracts/spec.md`
  - `openspec/specs/official-surface-reuse/spec.md`

- Interfaces, migrations, or operational risks:

  - No runtime interfaces change.
  - Routing history gains natural adoption evidence for the three capabilities.
  - Profile-repair and residual governance behavior should remain unchanged except for the
    no-history capability count.
