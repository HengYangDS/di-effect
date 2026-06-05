# Design: work-tracking-mcp-auth-fallback-removal

---

## Decision

Work-tracking provider environment resolution is an overlay merge only: process environment values
plus the selected env-file payload. The MCP auth-token fallback control is removed from public CLI
surfaces, runtime helper signatures, profile defaults, report inputs, and command construction.

The env helpers still return fallback metadata for stable report shape, but the values remain
explicitly false because no fallback path is applied.

---

## Rejected Alternatives

- Keep the flag as a no-op for older invocations.

  Rejected because this preserves a retired migration path as active command behavior and hides the
  fact that the env loader no longer derives provider values from MCP env inputs.

- Remove env-file overlay controls at the same time.

  Rejected because `--env-file` and `--no-env-file` are active provider-readiness behavior, not
  historical fallback residue.
