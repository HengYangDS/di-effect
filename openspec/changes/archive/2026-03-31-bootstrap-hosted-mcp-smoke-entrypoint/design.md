# Design: Bootstrap hosted MCP smoke entrypoint

## Context

The hosted OpenSpec smoke lane already exists as a diff-scoped proof step in CI templates. The
missing part is a stable repository entrypoint that owns path bootstrapping and keeps hosted CI
YAML free of repeated bootstrap logic.

______________________________________________________________________

## Decision

Use one thin Python wrapper under `scripts/run/` that:

- resolves the repository root with `bootstrap_script`
- applies the canonical repo PYTHONPATH
- delegates to `di_effect_tooling.mcp smoke`

This keeps the behavior under `proof-lane-execution`: the change is about how a hosted proof lane
executes, not about a new runtime subsystem or a new MCP capability owner.

______________________________________________________________________

## Rejected Alternatives

### Keep the inline module invocation in hosted YAML

Rejected because it preserves the implicit-path assumption and duplicates proof-lane behavior across
multiple hosted templates.

### Reuse the archived `converge-mcp-runtime-ci-boundaries` change

Rejected because `dev` no longer carries that active change directory. Reopening archived work would
confuse current lifecycle state; this fix needs its own active change scoped to the current replay.
