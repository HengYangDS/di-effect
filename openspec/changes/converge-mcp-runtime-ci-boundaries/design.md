# Design: Converge MCP Runtime Boundaries In CI

## Context

The branch pipeline is now executing on a local Docker-backed GitLab runner with minimal Linux
images. That exposed two real contracts:

1. the proof lane needs explicit base-tool bootstrap on slim images; and
1. the governed MCP/report/worktree helper graph must match the module dependency contracts that
   the policy lane enforces.

The failing imports were not random. They reflected helper ownership that had drifted after recent
MCP/report/runtime additions.

---

## Decisions

1. Keep user-facing MCP semantics unchanged and fix ownership at the helper layer.
   `cli` and `mcp.cli` now consume config or `mcp.runtime` wrappers instead of reaching directly
   into disallowed same-assembly targets.
1. Add one minimal governed worktree catalog surface.
   `repo.env` only needs parsed git worktree rows, not the full repair/bootstrap workflow, so the
   governed scope owns a small `worktree_catalog` helper instead of broadening the entire worktree
   runtime closure.
1. Update module dependency contracts to describe the real helper graph.
   `mcp.runtime` now explicitly owns provider runtime probe bridging, and `repo.support` now
   declares its dependency on the governed worktree catalog.
1. Bootstrap only the base tools the proof lane actually needs.
   The GitLab `before_script` now ensures `git`, `curl`, and CA certificates exist before policy
   or gitleaks steps run, without forcing reinstallation when the image already includes them.

---

## Consequences

- The policy lane evaluates the intended helper layering instead of failing on undeclared drift.
- Slim GitLab images keep working on the local Docker runner without hidden package assumptions.
- Future MCP/report/worktree helper changes have clearer places to land before module dependency
  contracts need another repair pass.
