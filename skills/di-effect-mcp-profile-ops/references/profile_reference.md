# MCP Profile Reference

## Profile Mapping

| Profile               | Intended use                                     |
| --------------------- | ------------------------------------------------ |
| `default`             | Baseline SSOT + runbook tooling                  |
| `docs-memory`         | Docs context with memory services                |
| `agentic-memory`      | Docs + memory + skills discovery/execution       |
| `agentic-team`        | Agentic memory + YouTrack team coordination      |
| `agentic-team-gitlab` | Agentic memory + GitLab work-provider alignment  |
| `data-platform`       | Data-platform verification (DB-focused overlays) |
| `agentic-verify`      | Alias of `data-platform`                         |
| `gitlab-first`        | Legacy GitLab compatibility profile              |

---

## Install and Render

```bash
# Install profile
python -m di_effect_tooling.mcp install --profile agentic-memory

# Install profile with YouTrack coordination
python -m di_effect_tooling.mcp install --profile agentic-team

# Render merged config
python -m di_effect_tooling.mcp render --output var/artifacts/mcp/rendered.mcp.json
```

---

## Diagnostics

```bash
# Path and server summary
python -m di_effect_tooling.mcp paths
python -m di_effect_tooling.mcp list

# Runtime diagnostics
python -m di_effect_tooling.mcp doctor --json
python -m di_effect_tooling.mcp doctor --strict --json

# Smoke tests
python -m di_effect_tooling.mcp smoke
python -m di_effect_tooling.mcp smoke --use-ai-config
```

---

## Inspector Workflow

```bash
# Strict inspector + smoke
python -m scripts.run.run_mcp_inspector --strict --smoke --profile docs-memory

# Agentic memory contract check
python -m scripts.run.run_mcp_inspector --strict --profile agentic-memory --no-smoke
```

---

## Troubleshooting Heuristics

- Failures in `doctor` first indicate environment or executable issues.
- Failures in `smoke` with passing `doctor` usually indicate server-level config or endpoint issues.
- Use rendered config diff as the primary artifact when debugging profile merges.
