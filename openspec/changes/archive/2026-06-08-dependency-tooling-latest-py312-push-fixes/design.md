# Design: Dependency Tooling Latest Py312 Push Fixes

## Decision

Keep the fix in the shared `RootIssueCheck` command-plane callable path by treating an explicitly
declared check usage string as more specific than the injected public command name.

## Rationale

The injected command name is a fallback for declarations that do not carry a usage string. When a
check already declares usage, that string is the only place option details such as `--log-json` can
be represented for the structured check-help renderer. Preserving it fixes the terminal-contract
help output without adding command-specific wrappers or changing check execution behavior.

## Boundaries

- Do not introduce a separate help renderer.
- Do not add compatibility aliases or forwarding command surfaces.
- Keep optional dependency metadata synchronized with the existing owner metadata and descriptor
  checks.
