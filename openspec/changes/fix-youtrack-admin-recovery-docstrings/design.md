# Design: Fix YouTrack Admin Recovery Docstrings

---

## Context

The local YouTrack runtime is now initialized, authenticated, and reachable
through MCP, but full policy still depends on the two touched work-tracking
modules keeping their helper docstrings compliant with repository pydoclint
rules. The code paths are already correct; the remaining work is constrained to
documentation shape and generated metadata refreshes.

---

## Goals / Non-Goals

**Goals:**

- Bring the targeted helper docstrings into compliance with the current
  pydoclint contract.
- Keep the change documentation-only with no runtime behavior changes.
- Normalize the one local YouTrack README path reference that still blocks the
  doc path guidance gate.
- Regenerate the required derived metadata after adding the tracked change.

**Non-Goals:**

- Change recovery flow semantics or Hub API behavior.
- Redesign local work-tracking readiness or provider boundaries.
- Sweep unrelated docstring debt in other packages.
- Rewrite unrelated local YouTrack runbook content.

---

## Decisions

- Limit source edits to the two reported work-tracking modules.
- Limit documentation edits to the single README path reference reported by the
  policy lane.
- Preserve all signatures and request payload logic; only docstring structure is
  adjusted.
- Use the existing repository generators to refresh derived metadata instead of
  hand-editing generated outputs.

---

## Risks / Trade-offs

- [Risk] Manual docstring edits can drift from function signatures.
  Mitigation: validate the touched modules with pydoclint.
- [Risk] Adding active OpenSpec artifacts can re-drift generated metadata.
  Mitigation: regenerate DocOS and RepoOS derived outputs after the change is
  added.

---

## Migration Plan

1. Keep the helper docstring edits local to the reported work-tracking modules.
1. Normalize the single README path reference reported by doc path guidance.
1. Add one minimal OpenSpec change that documents the maintenance scope.
1. Rebuild derived metadata and rerun full policy.
