# Governance Stack

`docker-compose.zitadel.yml` runs Zitadel v4.23.2 with its Postgres database for the
governance-chain service test (`tests/services/governance`). The first instance writes the
administrator personal access token into the directory named by
`DI_EFFECT_IT_ZITADEL_BOOTSTRAP`; the test creates that directory, reads the token and
removes the stack and the directory when the test ends.

| Variable                           | What it sets                                             |
| ---------------------------------- | -------------------------------------------------------- |
| `DI_EFFECT_IT_ZITADEL_PORT`        | The loopback HTTP port, also Zitadel's external port.    |
| `DI_EFFECT_IT_ZITADEL_BOOTSTRAP`   | The host directory mounted at `/zitadel/bootstrap`.      |
| `DI_EFFECT_IT_ZITADEL_DB_PASSWORD` | The throwaway password of the stack's Postgres database. |
| `DI_EFFECT_IT_ZITADEL_MASTERKEY`   | Zitadel's 32-character master key.                       |

The port is published on `127.0.0.1` only, and `host.docker.internal` maps to the host gateway
so Zitadel can call the claims webhook the test serves.

The acceptance runs in the services session; both tests are named in the data-platform spec:

```bash
env DI_EFFECT_IT_REAL=1 uv run --frozen --group services python -B -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -p no:xdist -o timeout_func_only=true tests/services/governance -q
```

```bash
env DI_EFFECT_IT_REAL=1 uv run --frozen --group services python -B -m pytest -c .config/checks/pytest/pytest.toml --rootdir=. -p no:xdist -o timeout_func_only=true tests/services/heavy/test_governance_provisions.py -q
```
