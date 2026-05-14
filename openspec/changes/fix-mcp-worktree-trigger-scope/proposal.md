# Proposal: Fix MCP worktree trigger scope

---

## Why

Local task-worktree creation and checkout hooks were doing more MCP work than their baseline
coordination responsibility required. That made unrelated docs or test fixture work depend on
repo-local MCP runtime setup and caused repeated bootstrap failures before the task-specific work
could begin.

Decision-record tests had the same shape as the earlier conflict fixture failure: temporary
repositories wrote ADR/DEC records without the registry that production discovery now requires.

## What Changes

In scope:

- Keep task-worktree post-create MCP config sync, but do not create the MCP venv unless
  `--mcp-ensure-venv` is requested.
- Make post-checkout MCP convergence repair only existing repo-local MCP config targets instead of
  creating them on every checkout.
- Scrub inherited local Python bindings and missing CA-bundle paths from post-create child command
  environments.
- Split task-worktree post-create command execution by responsibility so MCP sync, control-plane
  initialization, IDE template application, and child environment projection cannot drift as one
  mixed command module; add surface coverage that rejects unregistered post-create modules such as
  a generic `commands.py`.
- Seed decision-family registry fixtures in authoring, boundary, and integrity tests.
- Allow decision version-guard evidence-cell repair when a code refactor moves repository evidence
  without changing the decision ledger semantics.
- Filter environment-inapplicable requirement marker lines before repo-owned pip installs and root
  launcher host-env repair so universal locks do not emit platform-mismatch warnings during
  host-env repair.

Out of scope:

- Removing explicit MCP sync, render, smoke, or hosted proof lanes.
- Reintroducing implicit ADR/DEC directory discovery.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=task-worktree-mcp-trigger-scope; reuse=extend;
  change=task-worktree and checkout bootstrap paths keep MCP runtime preparation explicit while
  preserving config convergence for existing repo-local targets; facet:surface=cli
- `control-plane-coordination`: subject=task-worktree-post-create-surface; reuse=extend;
  change=post-create implementation modules are registered and role-scoped so mixed command
  modules cannot reappear unnoticed; facet:surface=cli
- `document-lifecycle`: subject=decision-registry-test-fixtures; reuse=extend; change=temporary
  decision-record tests seed the decision-family registry before exercising registry-backed
  discovery; facet:surface=docs
- `document-lifecycle`: subject=decision-evidence-reference-repair; reuse=extend; change=decision
  version guard treats evidence-only ledger path updates as maintenance while keeping semantic
  history rewrites blocked; facet:surface=docs
- `runtime-readiness`: subject=host-env-requirements-marker-filtering; reuse=extend;
  change=repo-owned pip installs and root launcher host-env repair filter universal lock marker
  lines for the active interpreter before invoking pip; facet:surface=cli
