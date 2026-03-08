# Agentic Team Templates

Purpose: reusable templates for multi-role agent collaboration bootstrap.

---

## Files

- `role-matrix.template.json`:
  canonical role responsibilities, required MCP servers, and done-evidence rules.
- `../../requirements/skills.curated.txt`:
  recommended curated skills to install from `openai/skills`.

---

## Usage

Bootstrap the local workspace and materialize runtime role state:

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace
```

The script writes runtime output to:
`var/tools/agents/team/role-matrix.json`

---

## Seat Model

- Target free-tier plan:
  `10 seats = 1 human (yheng as PM) + 9 agents`.
- Agent roles (MECE):
  `arch`, `dev`, `qa`, `ops`, `security`, `doc`, `data`, `analyst`, `ml`.

---

## First Principles

- Decomposition basis:
  split delivery into irreducible control loops:
  `scope`, `architecture`, `implementation`, `quality`, `operations`, `security`,
  `knowledge`, `data`, `intelligence`.
- Ownership rule:
  each loop has one primary owner and one closure artifact.
- Validity check:
  if two roles can close the same artifact, design is not MECE.
