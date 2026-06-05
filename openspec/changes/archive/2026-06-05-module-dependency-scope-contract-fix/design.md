# Design: Module Dependency Scope Contract Fix

---

## Context

The failing imports target helper modules that already belong to established module owners:

- OpenSpec audit report construction belongs with `di-effect-tooling.repo.openspec_spec`.
- Shared example path selection belongs with `di-effect-tooling.workflow.execution`.

The workflow source scope already allows dependencies on the workflow execution scope. After adding
the OpenSpec helper to the existing OpenSpec spec support scope, validation also exposes a concrete
artifact-defaults dependency from the audit report helper.

## Decision

Extend the existing `owned_paths` lists for the two established scopes. Add one allowed dependency
edge from `mod:di-effect-tooling.repo.openspec_spec` to
`mod:di-effect-tooling.repo.artifact_defaults`, because the audit report helper projects canonical
artifact paths from the repository artifact defaults registry.

## Alternatives Rejected

- Creating `repo.openspec_spec.control_plane_audit`: rejected because the helper is part of the
  existing OpenSpec spec support surface and does not need a separate owner.
- Creating `workflow.execution.example_catalog`: rejected because the file is a shared catalog for
  existing workflow execution controls, not an independent subsystem.
- Moving imports: rejected because the dependency direction is already valid once target ownership
  is declared.
- Inlining artifact paths in the audit report helper: rejected because that would duplicate the
  canonical artifact defaults registry.
