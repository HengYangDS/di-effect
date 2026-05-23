# Design

## Decision

Cache path resolution has one canonical rule:

- empty explicit path values are absent;
- absolute and home-expanded path values resolve to themselves;
- relative explicit path values resolve under the repository root passed by the caller.

The rule lives in `di_effect_tooling.cli.runtime_support.caching.paths`. Policy preflight cache
bindings reuse that helper instead of maintaining a second path interpretation.

## Boundary

This change does not alter cache file schema, cache keys, fingerprint computation, or cache hit
criteria. It only fixes the authority used to interpret relative path text.

## Rejected Alternative

Keeping cwd-relative env semantics would preserve the historical accident, but it leaves CI behavior
dependent on process launch details and conflicts with the existing command-context path semantics.
