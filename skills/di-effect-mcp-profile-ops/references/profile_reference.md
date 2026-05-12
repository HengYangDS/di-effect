# MCP Profile Reference

---

## Profile Mapping

| Profile          | Intended use                                     |
| ---------------- | ------------------------------------------------ |
| `default`        | Baseline SSOT + runbook tooling                  |
| `docs-memory`    | Docs context with memory services                |
| `agentic-memory` | Docs + memory + skills discovery/execution       |
| `agentic-team`   | Agentic memory + GitLab team coordination        |
| `data-platform`  | Data-platform verification (DB-focused overlays) |
| `agentic-verify` | Alias of `data-platform`                         |

---

## Validate and Sync

```bash
# Inspect resolved profile composition
di-effect workspace mcp explain-profile --profile agentic-memory

# Construct a reviewable target-specific payload without syncing client files
di-effect workspace mcp construct-profile \
  --profile agentic-memory \
  --target repo-local \
  --output var/artifacts/mcp/agentic-memory.repo-local.mcp.json

# Validate rendered profile composition
di-effect repo check mcp render --profile agentic-memory

# Check generated projections
di-effect workspace mcp sync-pkgdata --check
di-effect workspace mcp sync-examples --check
di-effect workspace mcp sync-local-clients --check --profile agentic-memory

# Refresh local client projections after review
di-effect workspace mcp sync-local-clients --profile agentic-memory
```

For GitLab projection, repeat with `--profile agentic-team` and verify work-tracking policy:

```bash
di-effect repo check runtime work-tracking provider-status \
  --provider gitlab \
  --mcp-profile agentic-team \
  --allow-adapter-mode \
  --json-output
```

---

## Diagnostics

```bash
# Profile contract
di-effect repo check mcp render --profile agentic-memory

# Runtime evidence when MCP-sensitive paths changed
di-effect repo check mcp service-evidence --any-age
```

Run the same render-contract loop for `agentic-team` only when the work-tracking provider is
`gitlab` or hosted projection is explicitly selected.

---

## Troubleshooting Heuristics

- Render-contract failures usually indicate assembly, template resolution, memory DB hygiene, or
  gate-required server coverage drift.
- Sync-check failures mean generated pkgdata, examples, or local client projections are stale.
- Use rendered contract output and sync diffs as the primary artifacts when debugging profile
  merges.
- Do not sync host configs when the render contract contradicts the intended provider tuple; fix
  assembly or work-tracking policy first.
