# Agentic Team Templates

Purpose: reusable templates for multi-role agent collaboration bootstrap.

---

## Files

- [`role-matrix.template.json`](role-matrix.template.json):
  canonical role responsibilities, seat activation rules, quantitative-domain activation matrix,
  required MCP servers, and done-evidence rules.

- [`.config/requirements/skills.curated.txt`](../../../requirements/skills.curated.txt):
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

- Stable control surface:
  `1 human + 1 coordinator + (6 core worker seats + 2 optional expansion seats)`.

- Core worker seats:
  `spec`, `design`, `build`, `verify`, `ship`, `knowledge`.

- Optional expansion seats:
  `guard`, `run`.

- Scenario domains such as `Tech`, `Data`, `Research`, `ML`, and `Trade` do not replace seats;
  they activate different subsets of the same seat model.

---

## First Principles

- Human interacts through IDE Agent surfaces; Human is not the default YouTrack front door.
- `OpenSpec` change modeling happens before `YouTrack` execution modeling.
- `Coordinator` is the only orchestration seat; there is no separate PM control loop.
- Each worker seat owns one primary closure artifact.
- If two seats can close the same artifact, the model is not MECE.
