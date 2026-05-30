# Data Map Tooling

Config-only stack for the data map app. Runtime commands are owned by the public
`di-effect tools data-map` command surface, and runtime state lives under `var/tools/data_map/`.

---

## Command Surface

- `di-effect tools data-map`: Generate health overrides and a data map snapshot from the demo
  pipeline.

  - Output: `var/tools/data_map/data_map.json` (or `DI_EFFECT_DATA_MAP_OUT_DIR`).
  - Optional health overrides: `DI_EFFECT_DATA_MAP_HEALTH_PATH`.

- `di-effect tools data-map --skip-snapshot`: Generate health override payloads only.

  - `DI_EFFECT_DATA_MAP_HEALTH_DATASETS`: Comma list of dataset ids.
  - `DI_EFFECT_DATA_MAP_HEALTH_TEMPLATE`: JSON template or mapping path.
  - `DI_EFFECT_DATA_MAP_HEALTH_OUT`: Output path (default:
    `var/tools/data_map/health_overrides.json`).

- `di-effect tools data-map --serve`: Generate artifacts and start the local API server (requires
  `uvicorn`).

---

## Dependencies (Optional)

- Local API server requirements: [`tools/data_map/requirements.txt`](requirements.txt)
- Install locally: `pip install -r tools/data_map/requirements.txt`

---

## Quickstart

- Local compose stack: [tools/data_map/docker-compose.data-map.yml](docker-compose.data-map.yml).
- Generate overrides + snapshot: `di-effect tools data-map`
- Start the local API server: `di-effect tools data-map --serve`
- Start the local data map service: `di-effect tools stacks up data_map`
- Stop the local data map service: `di-effect tools stacks down data_map`

---

## End-to-End Example (Local)

- Optional: point the service at a custom snapshot with `DI_EFFECT_DATA_MAP_PATH`.
- Example flow:

  - `di-effect tools data-map --serve`
  - `curl http://localhost:<DATA_MAP_PORT>/data-map`

---

## Advanced Usage

- Use `di-effect tools data-map` for local snapshot generation and override-only flows.
- Reuse an existing snapshot without overrides:
  `di-effect tools data-map --skip-overrides --data-map-path var/tools/data_map/data_map.json`
- Write outputs to a custom directory:
  `di-effect tools data-map --out-dir var/tools/data_map/custom`
- Generate overrides only: `di-effect tools data-map --skip-snapshot`

---

## Notes

- Sample overrides:
  [`examples/governance_and_quality/data_map_health_overrides.sample.toml`][example-data-map-health-overrides].
- Health fields are data map extensions, not policy keys; schema lives in
  [`docs/guides/data-platform/appendix.md#data-map-health-extension-optional`][guide-data-map-health-extension]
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

---

## State

- `var/tools/data_map/` stores snapshots and override payloads.
- `di-effect tools data-map` resolves `DATA_MAP_HOST` / `DATA_MAP_PORT` from process env first, then
  the local `.env.tools.local` override, then the tracked example template
  [`.config/env/tools/.env.tools.example`](../../.config/env/tools/.env.tools.example).

[example-data-map-health-overrides]: ../../examples/governance_and_quality/data_map_health_overrides.sample.toml
[guide-data-map-health-extension]: ../../docs/guides/data-platform/appendix.md#data-map-health-extension-optional
