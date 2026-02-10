# Data Map Tooling

Config-only stack for the data map app and helper scripts. Runtime state lives
under `var/tools/data_map/`.

## Scripts

- `scripts/generate_snapshot.py`: Build a data map snapshot from the demo pipeline.
  - Output: `var/tools/data_map/data_map.json` (or `DI_EFFECT_DATA_MAP_OUT_DIR`).
  - Optional health overrides: `DI_EFFECT_DATA_MAP_HEALTH_PATH`.
- `scripts/generate_health_overrides.py`: Generate health override payloads.
  - `DI_EFFECT_DATA_MAP_HEALTH_DATASETS`: Comma list of dataset ids.
  - `DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE`: JSON template or mapping path.
  - `DI_EFFECT_DATA_MAP_HEALTH_OUT`: Output path (default:
    `var/tools/data_map/health_overrides.json`).

## State

- `var/tools/data_map/` stores snapshots and override payloads.
