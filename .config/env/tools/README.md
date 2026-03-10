# Tools Runtime Env

Runtime env templates for tool stacks.

## Files

- `.env.tools.example`: template (copy to `.env.tools.local`).
- `.env.tools.local`: local runtime config (gitignored).

---

## Usage

Compose stacks read values from `.config/env/tools/.env.tools.local`.

Keep local env layout aligned with template:

```bash
python -m scripts.maintenance.sync_tools_env_local --check
python -m scripts.maintenance.sync_tools_env_local --apply
```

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
