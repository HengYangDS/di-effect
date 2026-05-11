# Design: Harden agent entry branch-role contract

## Decision

Treat branch role as a semantic contract that every tracked entry surface must mirror.

The repository already enforces the correct branch-publication model in one place: `task/*` is local
execution state, `integration/*` is local proof state, and `submit/*` is the only
developer-publishable remote review branch. The defect was not missing policy. The defect was that
entrypoint guidance did not restate enough of that policy, so a host could synthesize a second
workflow dialect.

The fix therefore stays at the entry-contract layer:

1. `AGENTS.md` and `rules/agents/agents.md` must explicitly state the branch-role contract.
1. Thin host adapters that already restate task-worktree behavior must also restate the same
   branch-role contract.
1. The agent-guide contract check must validate semantic marker presence without coupling the rule
   to one exact line-wrap layout.

---

## Consequences

- Agents and host adapters receive a single authoritative answer at the point where they decide how
  to publish or close work.
- The check layer now enforces principle-level guidance instead of brittle formatting details.
- No new branch role, exception path, or second implementation surface is introduced; the change
  only mirrors the existing canonical branch-promotion model into the entry contract.
