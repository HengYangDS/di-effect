# Rules Overview

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Rules Index](../../rules/README.md)

This page is a documentation mirror for Sphinx navigation. The canonical rule entrypoint is
[rules/README.md](../../rules/README.md); if this page and the rule source disagree, fix this page
or the lower projection and obey the canonical rule source.

## Rule System

Rules compile higher-authority facts into operating behavior. They do not own architecture,
capability semantics, or command registries. A durable rule is valid only when it changes loading,
mutation, validation, closeout, or escalation.

Authority order:

1. [Tao](../../system/tao.md)
1. [Docs Index](../README.md), ADRs, DECs, and OpenSpec specs
1. Machine policy under `docs/_meta/` and `.config/tooling/repo/`
1. [Rules](../../rules/README.md)
1. Local conventions

## Entry Points

| Need                             | Canonical surface                                                  |
| -------------------------------- | ------------------------------------------------------------------ |
| Rule kernel and surface coverage | [rules/README.md](../../rules/README.md)                           |
| Agent execution protocol         | [rules/agents/agents.md](../../rules/agents/agents.md)             |
| Active repo-wide directives      | [rules/agents/directives.md](../../rules/agents/directives.md)     |
| Autonomy defaults                | [rules/agents/autonomy.md](../../rules/agents/autonomy.md)         |
| Control-plane coordination       | [rules/agents/coordination.md](../../rules/agents/coordination.md) |
| Engineering decision interface   | [rules/guidelines.md](../../rules/guidelines.md)                   |
| Lint and prose schemas           | [rules/lint/README.md](../../rules/lint/README.md)                 |

## Working Rules That Matter During Onboarding

- Resolve the governed subject before creating or editing a new surface.
- If a task requires tracked repo changes, create or reuse a linked `task/*` worktree first.
- Keep the primary checkout on `dev` as coordination and integration root.
- Use `di-effect ...` for public repository workflows.
- Do not publish `task/*` or `integration/*`; export remote review through `submit/*`.
- Treat `var/` as runtime evidence and generated state, not source truth.
- Prefer existing owner surfaces over new wrappers, aliases, or compatibility shells.
- Run the narrowest sufficient proof lane and keep evidence with the transition.

## Agent-Specific Reading

Agents should read:

1. [Agent Guide](../../rules/agents/agents.md)
1. [Active Agent Directives](../../rules/agents/directives.md)
1. [Autonomy Defaults](../../rules/agents/autonomy.md)
1. [Coordination](../../rules/agents/coordination.md)
1. Path-specific skill activation output from `di-effect control-plane check skill-activation`

The active directive currently governs docs paths, so new or rewritten command guidance must
converge on the `di-effect` root command plane and avoid noncanonical wrappers.

## See Also

- [Guidelines Overview](guidelines-overview.md)
- [Contributing](contributing.md)
- [Runbook Registry](../guides/reference/runbook-registry.md)
