# Tools Runtime Env

Runtime env templates for tool stacks.

## Files

- `.env.tools.example`: canonical template committed to git.
- `.env.tools.local`: local runtime overrides (gitignored, never commit).

---

## Mapping Contract

`tools` env uses strict 1:1 mapping between template and local file:

- Source of keys/order/comments: `.env.tools.example`
- Local realization: `.env.tools.local`
- Compose contract source of truth: every `${VAR}` referenced by
  `tools/**/docker-compose*.yml|yaml` must be declared in `.env.tools.example`
  (enforced by `python -m scripts.checks.check_config_layout`).
- Env-file pointer contract: work-tracking and cutover `*_ENV_FILE` keys in
  `.env.tools.example` must point to `.config/env/tools/.env.tools.local` so
  scripts and local overrides stay aligned.
- Code contract source of truth: Python code should import env path constants from
  `di_effect_tooling.repo.env` (for example `TOOLS_ENV_LOCAL_REL`, `TOOLS_ENV_EXAMPLE_REL`)
  instead of hard-coded `.config/env/...` strings.
- Synchronization tool:

```bash
python -m scripts.maintenance.sync_tools_env_local --check
python -m scripts.maintenance.sync_tools_env_local --apply
```

The sync command preserves local values, rewrites ordering to template order, and drops extra keys
that are no longer part of the canonical template.

---

## Ordering

Template keys are grouped in this sequence for review/readability:

1. Runtime foundations
1. Shared integrations
1. DAG/scheduler tools (Airflow, Dagster, Prefect, DolphinScheduler)
1. Data/metadata tools
1. Analytics/observability
1. Work-tracking and cutover gates

Section order (including DAG adjacency) is enforced by
`python -m scripts.checks.check_config_layout`.

---

## Portability Rules

- Do not commit machine-specific absolute paths (for example, user-profile absolute paths).
- Prefer host aliases (`host`, `localhost`) and repo-relative artifact paths (`var/...`).
- Keep secrets as placeholders (`__SET_ME__`) in `.env.tools.example`; set real values only in
  `.env.tools.local`.

---

## Key Families

Optional globals:

- `DI_EFFECT_DEFAULT_HOST`
- `DI_EFFECT_DEFAULT_BIND_HOST`
- `DI_EFFECT_DEFAULT_PORT`
- `AUTONOMY_*` for docker-first autonomy scheduler runtime tuning
  (`AUTONOMY_PROFILE`, `AUTONOMY_CYCLE_STAGE`, `AUTONOMY_VERIFY_MODE`, etc.).

Required for GitLab-first work-tracking readiness gates:

- `DI_EFFECT_GITLAB_URL`
- `DI_EFFECT_GITLAB_TOKEN`
- `DI_EFFECT_GITLAB_PROJECT_ID`

Work-tracking ops cycle keys use the policy-prefixed namespace only:

- Use `DI_EFFECT_POLICY_WORK_TRACKING_OPS_*`
- Legacy `DI_EFFECT_WORK_TRACKING_OPS_*` keys are deprecated and rejected by config layout checks.
