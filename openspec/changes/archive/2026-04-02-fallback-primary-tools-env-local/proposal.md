# Proposal: Fallback primary tools env local

______________________________________________________________________

## Why

The repository now standardizes tracked changes through linked `task/*` worktrees, but many local
tool entrypoints still assume the current checkout has its own `.config/env/tools/.env.tools.local`
file. In local-first practice that is the wrong assumption: the primary checkout usually owns the
operator's machine-local tools env, while task worktrees stay lightweight and may only carry tracked
example files.

Without a fallback, task worktrees can silently lose the operator's repo-local tools values and
drop to tracked examples or ambient process env. That breaks the intended local-first experience for
MCP template rendering and other repo env consumers.

______________________________________________________________________

## What Changes

In scope:

- teach repo env helpers to fall back to the primary worktree's `.config/env/tools/.env.tools.local`
  when the current task worktree lacks its own local tools env file
- preserve the existing precedence rule that a task worktree's own local tools env wins when present
- cover the fallback in focused repo env and MCP template tests

Out of scope:

- changing readiness, provider, or runtime-probe behavior beyond the env resolution surface
- changing tracked `.env.tools.example` contents or introducing new env files
- altering process-env precedence for unrelated MCP template keys

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `defaults-governance`: change=repo-local tools env resolution MUST reuse the primary worktree
  local overlay for linked task worktrees before falling back to tracked example files

If one work item spans multiple independent live capability invariants, split it into
separate changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/env.py`
  - `tests/unit/di_effect_tooling/test_repo_env.py`
  - `tests/unit/di_effect_tooling/test_mcp_config.py`
  - `openspec/specs/defaults-governance/spec.md`

- Interfaces, migrations, or operational risks:

  - linked task worktrees without a local tools env will now resolve the primary checkout local
    tools env instead of dropping directly to tracked examples
  - current task-worktree local overrides remain authoritative, so existing explicit local setups do
    not change behavior
