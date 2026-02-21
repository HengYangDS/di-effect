# Data Map Tooling

Config-only stack for the data map app and helper scripts. Runtime state lives
under `var/tools/data_map/`.

______________________________________________________________________

## Scripts

- `scripts/generate_snapshot.py`: Build a data map snapshot from the demo pipeline.
  - Output: `var/tools/data_map/data_map.json` (or `DI_EFFECT_DATA_MAP_OUT_DIR`).
  - Optional health overrides: `DI_EFFECT_DATA_MAP_HEALTH_PATH`.
- `scripts/generate_health_overrides.py`: Generate health override payloads.
  - `DI_EFFECT_DATA_MAP_HEALTH_DATASETS`: Comma list of dataset ids.
  - `DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE`: JSON template or mapping path.
  - `DI_EFFECT_DATA_MAP_HEALTH_OUT`: Output path (default:
    `var/tools/data_map/health_overrides.json`).
- `scripts/run_local.py`: Cross-platform runner for overrides + snapshot + optional API server.
  - `--serve` starts the local API server (requires `uvicorn`).

Optional dependencies:

- `pip install -r tools/data_map/requirements.txt` (FastAPI + Uvicorn for local API).

______________________________________________________________________

## Dependencies (Optional)

- Local API server: `python -m pip install -r tools/data_map/requirements.txt`

______________________________________________________________________

## Quickstart

- Generate overrides + snapshot (cross-platform):
  `python tools/data_map/scripts/run_local.py`
- Start the local API server:
  `python tools/data_map/scripts/run_local.py --serve --port 8000`
- Run the local data map service:
  `docker compose -f tools/data_map/docker-compose.data-map.yml up -d`

______________________________________________________________________

## End-to-End Example (Local)

- Optional: point the service at a custom snapshot with `DI_EFFECT_DATA_MAP_PATH`.
- Example flow:
  - `python tools/data_map/scripts/run_local.py --serve --port 8000`
  - `curl http://localhost:8000/data-map`

______________________________________________________________________

## Advanced Usage

- Reuse an existing snapshot without overrides:
  `python tools/data_map/scripts/run_local.py --skip-overrides --data-map-path var/tools/data_map/data_map.json`
- Write outputs to a custom directory:
  `python tools/data_map/scripts/run_local.py --out-dir var/tools/data_map/custom`
- Generate overrides only:
  `python tools/data_map/scripts/run_local.py --skip-snapshot`

______________________________________________________________________

## Notes

- Sample overrides: `examples/data_platform/governance/data_map_health_overrides.sample.json`.
- Health fields are data map extensions, not policy keys; schema lives in
  `docs/ssot/guides/data-platform/90_APPENDIX.md` (Appendix N.2).

______________________________________________________________________

## Environment Variables

| Name                                 | Purpose                                  | Default                                    |
| ------------------------------------ | ---------------------------------------- | ------------------------------------------ |
| `DI_EFFECT_DATA_MAP_PATH`            | Snapshot path read by the service        | `var/tools/data_map/data_map.json`         |
| `DI_EFFECT_DATA_MAP_OUT_DIR`         | Snapshot output directory                | `var/tools/data_map/`                      |
| `DI_EFFECT_DATA_MAP_HEALTH_PATH`     | Health overrides for snapshot generation | unset                                      |
| `DI_EFFECT_DATA_MAP_HEALTH_DATASETS` | Dataset ids for override generation      | `ds://market/minute_rt`                    |
| `DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE` | Override template or mapping path        | unset                                      |
| `DI_EFFECT_DATA_MAP_HEALTH_OUT`      | Overrides output path                    | `var/tools/data_map/health_overrides.json` |

______________________________________________________________________

## State

- `var/tools/data_map/` stores snapshots and override payloads.
