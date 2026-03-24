# Bootstrap Reference

---

## Core Command

```bash
python -m scripts.ops.bootstrap_agentic_team_workspace
```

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

- `.config/env/tools/.env.tools.local` should define:
  `DI_EFFECT_YOUTRACK_PORT`,
  `YOUTRACK_MCP_URL`,
  `YOUTRACK_MCP_AUTH_HEADER`.
- Seat model SSOT:
  `1 human + 1 coordinator + (6 core worker seats + 2 optional expansion seats)`.
- Role template source:
  `.config/tooling/agents/team/role-matrix.template.json`.
- Runtime role matrix output:
  `var/tools/agents/team/role-matrix.json`.
