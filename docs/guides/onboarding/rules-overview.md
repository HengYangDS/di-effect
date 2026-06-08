# Rules Overview

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Rules Index](../../../rules/README.md)

This page is a docs-side map to the rule system. The canonical rule entrypoint is
[rules/README.md](../../../rules/README.md). If this mirror and the rule source disagree, obey the
rule source and repair the lower projection when it is in scope.

## Rule Boundary

Rules compile higher-authority facts into operating behavior. Use them when the question is about:

- loading order;
- mutation discipline;
- validation and proof gates;
- closeout and publication discipline; or
- escalation when authority conflicts.

Do not use rules as a second policy store. Architecture facts, capability semantics, command
registries, and machine-enforced paths belong to their SSOT, ADR/DEC, OpenSpec, schema, TOML, JSON,
or runbook owner.

When authorities conflict, read in this order:

1. [Tao](../../../system/tao.md)
1. [Docs Index](../../README.md), ADRs, DECs, and OpenSpec specs
1. Machine policy under `docs/_meta/` and `.config/tooling/repo/`
1. [Rules](../../../rules/README.md)
1. Local conventions

---

## Entry Points

- [rules/README.md](../../../rules/README.md): rule kernel, authority order, surface coverage, and
  mutation discipline.
- [rules/agents/agents.md](../../../rules/agents/agents.md): agent execution protocol.
- [rules/agents/directives/active.md](../../../rules/agents/directives/active.md): active repo-wide
  directives.
- [rules/agents/protocol/autonomy.md](../../../rules/agents/protocol/autonomy.md): autonomy defaults
  and reporting.
- [rules/agents/protocol/coordination.md][guide-coordination]: control-plane coordination.
- [rules/guidelines.md](../../../rules/guidelines.md): engineering decision interface.
- [rules/lint/README.md](../../../rules/lint/README.md): lint schemas and prose policy.

---

## Onboarding Stops

Stop and resolve authority before continuing when:

- the governed subject owner is unclear;
- a tracked repo change is happening outside a linked `task/*` worktree;
- command guidance introduces a noncanonical wrapper or direct module invocation;
- a `task/*` or `integration/*` branch is about to be published;
- generated state under `var/` or `docs/_generated/` is being treated as owner truth;
- a wrapper, alias, deprecated shell, or compatibility surface is proposed; or
- proof does not match the changed subject.

---

## Agent Path

Agents should resolve the current execution protocol through:

1. [Agent Guide](../../../rules/agents/agents.md)
1. [Active Agent Directives](../../../rules/agents/directives/active.md)
1. [Autonomy Defaults](../../../rules/agents/protocol/autonomy.md)
1. [Coordination](../../../rules/agents/protocol/coordination.md)
1. Path-specific skill activation output from `di-effect control-plane check skill-activation`

For docs paths, current skill activation resolves to SSOT doc governance. New or rewritten command
guidance must converge on the `di-effect` root command plane and avoid noncanonical wrappers.

---

## See Also

- [Guidelines Overview](guidelines-overview.md)
- [Contributing](../../../CONTRIBUTING.md)
- [Runbook Registry](../reference/runbook-registry.md)

[guide-coordination]: ../../../rules/agents/protocol/coordination.md
