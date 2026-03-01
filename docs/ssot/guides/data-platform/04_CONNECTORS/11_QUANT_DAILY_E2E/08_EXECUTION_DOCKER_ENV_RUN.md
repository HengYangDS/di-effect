# Execution (Docker + Env + Run)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Daily E2E](../11_QUANT_DAILY_E2E.md)

> **Section Goal**: Provide a reproducible runbook for local E2E validation.

Start integration services (RUN-40; add `--profile heavy` for MSSQL/DolphinDB).

Env vars (minimum):

```text
DI_EFFECT_IT_MYSQL_HOST=localhost
DI_EFFECT_IT_MYSQL_USER=admin
DI_EFFECT_IT_MYSQL_PASSWORD=ChangeMe_123!
DI_EFFECT_IT_MYSQL_DATABASE=app_db
DI_EFFECT_IT_MYSQL_PORT=3306
```

Note: If required MySQL env vars are missing, the demo attempts to load
`.config/env/integration/.env.integration.local` (fallback
`.config/env/integration/.env.integration.example`, then repo root `.env.integration.*`).

Optional DolphinDB:

```text
DI_EFFECT_E2E_USE_DOLPHINDB=1
DI_EFFECT_IT_DOLPHINDB_URL=localhost:8848
DI_EFFECT_IT_DOLPHINDB_USER=admin
DI_EFFECT_IT_DOLPHINDB_PASSWORD=ChangeMe_123!
```

Note: the integration compose includes a DolphinDB bootstrap that switches the admin password to
`ChangeMe_123!`.

Optional artifacts:

```text
DI_EFFECT_E2E_KEEP_ARTIFACTS=1
DI_EFFECT_E2E_RESET_DOLPHINDB=1
DI_EFFECT_E2E_ARTIFACTS_DIR=/abs/path/to/var/artifacts/e2e
```

Optional PIT as-of override:

```text
RunContext drives as-of determinism; override by building a custom run_context:

python - <<'PY'
import logging
from pathlib import Path

from examples.quant_scenarios.daily_factor_pipeline import _build_quant_daily_pipeline
from examples.solutions.data_platform._shared._run_context_utils import build_run_context

logging.basicConfig(level='INFO', format='%(message)s')
logger = logging.getLogger(__name__)

run_context = build_run_context(trade_date='2026-01-02', as_of_ts='2026-01-02T15:00:00')
spec = _build_quant_daily_pipeline(
    checkpoint_path=Path('var/artifacts/e2e/<trade_date>/snapshot_checkpoint.json'),
    trade_date='2026-01-02',
    run_context=run_context,
)
logger.info(spec.run_context)
PY
```

Run the demo:

```text
RUN-80 examples.quant_scenarios.daily_factor_pipeline
```
