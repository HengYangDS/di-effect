# Bootstrap Reference

---

## Core Command

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace
```

Implementation: [`scripts/ops/bootstrap_agentic_team_workspace.py`](../../../scripts/ops/bootstrap_agentic_team_workspace.py)

---

## Dry Run

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace --dry-run
```

---

## Optional Skills Install

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace \
  --install-curated-skills \
  --curated-skills linear,gh-address-comments,gh-fix-ci
```

---

## Critical Inputs

- Local tool env override `.config/env/tools/.env.tools.local` should define:
  `DI_EFFECT_YOUTRACK_PORT`,
  `YOUTRACK_MCP_URL`,
  `YOUTRACK_MCP_AUTH_HEADER`.
  Bootstrap new workspaces from [`.config/env/tools/.env.tools.example`](../../../.config/env/tools/.env.tools.example).

- Seat model SSOT:
  `1 human + 1 coordinator + (6 core worker seats + 2 optional expansion seats)`.

- Role template source:
  [`.config/tooling/agents/team/role-matrix.template.json`](../../../.config/tooling/agents/team/role-matrix.template.json).

- Runtime role matrix output:
  `var/tools/agents/team/role-matrix.json`.
