# Data Map Tooling

Config-only stack for the data map app and helper scripts. Runtime state lives under
`var/tools/data_map/`.

---

## Scripts

- [`scripts/generate_snapshot.py`](scripts/generate_snapshot.py): Build a data map snapshot from the demo pipeline.

  - Output: `var/tools/data_map/data_map.json` (or `DI_EFFECT_DATA_MAP_OUT_DIR`).
  - Optional health overrides: `DI_EFFECT_DATA_MAP_HEALTH_PATH`.

- [`scripts/generate_health_overrides.py`](scripts/generate_health_overrides.py): Generate health override payloads.

  - `DI_EFFECT_DATA_MAP_HEALTH_DATASETS`: Comma list of dataset ids.
  - `DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE`: JSON template or mapping path.
  - `DI_EFFECT_DATA_MAP_HEALTH_OUT`: Output path (default:
    `var/tools/data_map/health_overrides.json`).

- [`scripts/run_local.py`](scripts/run_local.py): Cross-platform runner for overrides + snapshot + optional API server.

  - `--serve` starts the local API server (requires `uvicorn`).

Optional dependencies:

- [`tools/data_map/requirements.txt`](requirements.txt): FastAPI + Uvicorn for the local API.
  Install with `pip install -r tools/data_map/requirements.txt`.

---

## Dependencies (Optional)

- Local API server requirements: [`tools/data_map/requirements.txt`](requirements.txt)
- Install locally: `python -m pip install -r tools/data_map/requirements.txt`

---

## Quickstart

- Local helper script: [tools/data_map/scripts/run_local.py](scripts/run_local.py).
- Local compose stack: [tools/data_map/docker-compose.data-map.yml](docker-compose.data-map.yml).
- Generate overrides + snapshot (cross-platform): `python tools/data_map/scripts/run_local.py`
- Start the local API server: `python tools/data_map/scripts/run_local.py --serve`
- Run the local data map service:
  `docker compose --env-file .config/env/tools/.env.tools.local -f tools/data_map/docker-compose.data-map.yml up -d`

---

## End-to-End Example (Local)

- Optional: point the service at a custom snapshot with `DI_EFFECT_DATA_MAP_PATH`.
- Example flow:

  - `python tools/data_map/scripts/run_local.py --serve`
  - `curl http://localhost:<DATA_MAP_PORT>/data-map`

---

## Advanced Usage

- Reuse [tools/data_map/scripts/run_local.py](scripts/run_local.py) for local snapshot generation and
  override-only flows.

- Reuse an existing snapshot without overrides:
  `python tools/data_map/scripts/run_local.py --skip-overrides --data-map-path var/tools/data_map/data_map.json`

- Write outputs to a custom directory:
  `python tools/data_map/scripts/run_local.py --out-dir var/tools/data_map/custom`

- Generate overrides only: `python tools/data_map/scripts/run_local.py --skip-snapshot`

---

## Notes

- Sample overrides: [`examples/governance_and_quality/data_map_health_overrides.sample.toml`](../../examples/governance_and_quality/data_map_health_overrides.sample.toml).
- Health fields are data map extensions, not policy keys; schema lives in
  [`docs/guides/data-platform/appendix.md#data-map-health-extension-optional`](../../docs/guides/data-platform/appendix.md#data-map-health-extension-optional)
  (Data Map Health Extension - Optional).

---

## Environment Variables

| Name                                 | Purpose                                              | Default                                                                              |
| ------------------------------------ | ---------------------------------------------------- | ------------------------------------------------------------------------------------ |
| `DI_EFFECT_DATA_MAP_PATH`            | Snapshot path read by the service                    | `var/tools/data_map/data_map.json`                                                   |
| `DI_EFFECT_DATA_MAP_OUT_DIR`         | Snapshot output directory                            | `var/tools/data_map/`                                                                |
| `DI_EFFECT_DATA_MAP_HEALTH_PATH`     | Health overrides for snapshot generation (JSON/TOML) | unset                                                                                |
| `DI_EFFECT_DATA_MAP_HEALTH_DATASETS` | Dataset ids for override generation                  | `ds://market/minute_rt`                                                              |
| `DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE` | Override template or mapping path                    | unset                                                                                |
| `DI_EFFECT_DATA_MAP_HEALTH_OUT`      | Overrides output path                                | `var/tools/data_map/health_overrides.json`                                           |
| `DATA_MAP_HOST`                      | Local API server host                                | [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example) |
| `DATA_MAP_PORT`                      | Local API server port                                | [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example) |
| `DATA_MAP_BOOTSTRAP_PACKAGES`        | Extra bootstrap packages for container startup       | [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example) |

---

## State

- `var/tools/data_map/` stores snapshots and override payloads.
- [`scripts/run_local.py`](scripts/run_local.py) resolves `DATA_MAP_HOST` / `DATA_MAP_PORT` from process env first, then
  the local `.env.tools.local` override, then the tracked example template [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example).
