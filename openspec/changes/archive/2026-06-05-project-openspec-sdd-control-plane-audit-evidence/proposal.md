# Proposal: OpenSpec SDD Control Plane Audit Evidence

---

## Why

The SDD control-plane boundary model now distinguishes mutable truth, derived projections,
validation gates, and residual review signals. That contract is still mostly textual. Maintainers
need one executable, read-only evidence surface that enumerates those classes with traceable path or
command identity, without turning the audit into a mutating repair command or a second owner
registry.

## What Changes

- Add a read-only OpenSpec control-plane audit report command.
- Emit complete JSON evidence and a Markdown review summary under canonical OpenSpec artifact paths.
- Classify audit rows by boundary class and preserve path or command traceability for each row.
- Keep residual findings as review evidence only; remediation remains a separate explicit OpenSpec
  change.

## Non-Goals

- No automatic repair of live specs, capability profiles, dynamic facet policy, active changes,
  archive history, generated projections, or worktree residue.
- No central OpenSpec capability registry.
- No rewrite of archived OpenSpec history.
- No replacement for existing validation gates.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `openspec-validation`: subject=openspec-sdd-control-plane-audit-evidence; reuse=extend;
  change=repo-local OpenSpec validation evidence exposes a read-only control-plane audit report with
  boundary-class rows traceable to path or command identity; facet:lifecycle=validation, runtime;
  facet:surface=cli,schema; facet:execution=host; facet:consumer=agent,human;
  facet:authority=repo-local

## Impact

- Affected command plane:

  - `di-effect repo openspec control-plane-audit`

- Affected artifacts:

  - `var/artifacts/openspec/control_plane_audit.json`
  - `var/artifacts/openspec/control_plane_audit.md`

- Affected tests:

  - focused OpenSpec CLI and control-plane audit report tests
