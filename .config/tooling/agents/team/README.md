# Agentic Team Templates

Purpose: reusable templates for multi-role agent collaboration bootstrap.

---

## Files

- `role-matrix.template.json`:
  canonical role responsibilities, required MCP servers, and done-evidence rules.
- `skills.curated.txt`:
  recommended curated skills to install from `openai/skills`.

---

## Usage

Bootstrap the local workspace and materialize runtime role state:

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace
```

The script writes runtime output to:
`var/tools/agents/team/role-matrix.json`
