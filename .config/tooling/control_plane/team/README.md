# Agentic Team Templates

Purpose: reusable templates for local-first human and agent collaboration bootstrap.

---

## Files

- [`role-matrix.template.json`](role-matrix.template.json): canonical role responsibilities,
  dynamic-worker routing hints, quantitative-domain activation guidance, required MCP servers, and
  done-evidence rules.
- [`.config/requirements/skills.curated.txt`](../../../requirements/skills.curated.txt): recommended
  curated skills to install from `openai/skills`.

---

## Usage

Bootstrap the local workspace by validating the selected provider/profile tuple and MCP assembly
before materializing runtime role state:

```bash
di-effect repo check runtime work-tracking provider-status \
  --provider control_plane \
  --mcp-profile agentic-memory \
  --json-output
di-effect repo check mcp render --profile agentic-memory
di-effect workspace mcp sync-local-clients --check --profile agentic-memory
```

The runtime role output path is: `var/tools/control_plane/team/role-matrix.json`

---

## Collaboration Kernel

- Stable control surface: `1 human + 1 coordinator + N dynamic workers`.
- Preferred routing labels: `spec`, `design`, `build`, `verify`, `ship`, `knowledge`, `guard`,
  `run`.
- Scenario domains such as `Tech`, `Data`, `Research`, `ML`, and `Trade` do not replace the kernel;
  they activate different routing labels for different transitions.

---

## First Principles

- Human interacts through IDE Agent surfaces; the repo-local control plane is the default local
  authority surface.
- `OpenSpec` change modeling happens before provider projection.
- `Coordinator` is the only orchestration role; there is no separate PM control loop.
- Each active worker owns one primary closure artifact for the transition slice it executes.
- If two active workers can close the same artifact without explicit ownership, the model is not
  MECE.
