# Design: Add explicit authority projection command

## Context

The repo already has three layers:

1. local-first control-plane mutation under `var/tools/agents/*`
1. provider adapters and generic mirror scripts
1. single-master policy that names `YouTrack` as authority

What it lacked was a narrow entry surface between layers 1 and 2. Operators either stayed fully
local or had to remember a separate work-tracking script. That kept the local-first model honest,
but it made authority projection too indirect.

______________________________________________________________________

## Decisions

1. Add one explicit `agents` root command instead of hidden dual writes.
   `project` is dry-run by default and requires `--apply` to mutate the authority provider.
1. Keep the source side fixed to `control_plane`.
   The command is for local-first agent workflows only. More general cross-provider mirroring
   remains the responsibility of the generic work-tracking script.
1. Share the mirror algorithm.
   A new `di_effect_tooling.work_tracking.mirror` helper owns plan/apply payload logic so the
   script and `agents` command stay behaviorally aligned.
1. Keep authority selection policy-driven.
   `project` targets the configured single-master authority; it does not expose a second provider
   policy dialect from the `agents` CLI.

______________________________________________________________________

## Consequences

- `YouTrack` becomes practically usable from the local-first agent workflow without violating the
  local-first boundary.
- The repo still avoids ambiguous dual-write semantics.
- The generic work-tracking script remains available for broader provider-to-provider mirror cases.
