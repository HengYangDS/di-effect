# CLI Config Precedence

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Goals

- Provide a single, predictable precedence order for repo CLI scripts.
- Keep config sources explicit (CLI, env, file) and auditable.

______________________________________________________________________

## Governed Entrypoint

- Canonical wrapper: `prepare_cli_args(...)`
- Required shared options: `CONFIG_OPTION`, `CONFIG_SECTION_OPTION`, `LOG_JSON_OPTION`
- Required wiring token: `script_path=Path(__file__)`
- Governed entrypoints should construct their runtime namespace through `prepare_cli_args(...)` directly.

______________________________________________________________________

## Governed Entrypoint

- Canonical wrapper: `prepare_cli_args(...)`
- Required shared options: `CONFIG_OPTION`, `CONFIG_SECTION_OPTION`, `LOG_JSON_OPTION`
- Required wiring token: `script_path=Path(__file__)`
- Governed entrypoints should construct their runtime namespace through `prepare_cli_args(...)` directly.

______________________________________________________________________

## Governed Entrypoint

- Canonical wrapper: `prepare_cli_args(...)`
- Required shared options: `CONFIG_OPTION`, `CONFIG_SECTION_OPTION`, `LOG_JSON_OPTION`
- Required wiring token: `script_path=Path(__file__)`
- Governed entrypoints should construct their runtime namespace through `prepare_cli_args(...)` directly.

______________________________________________________________________

## Precedence Order (Highest to Lowest)

1. CLI options (`--flag`, `--value`)
1. Environment variables (`DI_EFFECT_<SCRIPT>_<KEY>`)
1. Config file values (`--config` + optional `--config-section`)
1. Script defaults

______________________________________________________________________

## Environment Prefix

The prefix is derived from the script filename:

- Script: [`scripts/run/run_policy.py`](../../../scripts/run/run_policy.py)
- Prefix: `DI_EFFECT_RUN_POLICY_`

Keys map to option names (uppercased). Example:

- CLI option: `--evidence-dir`
- Env var: `DI_EFFECT_RUN_POLICY_EVIDENCE_DIR`

______________________________________________________________________

## Config File Format

- Supported formats: TOML (`.toml`) and JSON (`.json`).
- The config must contain a mapping at the top level.
- `--config-section` accepts a dotted path (nested tables or keys).

Example TOML:

```toml
[policy]
evidence_dir = "var/evidence/policy"
verbose_output = true
```

Example JSON:

```json
{
  "policy": {
    "evidence_dir": "var/evidence/policy",
    "verbose_output": true
  }
}
```

Then invoke:

- `python -m scripts.run.run_policy --config config.toml --config-section policy`

______________________________________________________________________

## Inspect Resolution

Use the doctor command to inspect resolved values and sources:

- `di-effect doctor config --script scripts/run/run_policy.py --key evidence_dir --json`
- Add `--check` to exit non-zero when defaults are used.

______________________________________________________________________

## Export Resolved Config

Use `--export` to emit resolved values as TOML/JSON for CI reproducibility:

- `di-effect doctor config --script scripts/run/run_policy.py --export --export-output var/config/policy.resolved.toml`
- Add `--export-format json` for JSON output.

______________________________________________________________________

## Generate Templates

Use doctor to generate a config template (TOML by default):

- Template command:

  ```bash
  di-effect doctor config --template --script scripts/run/run_policy.py --config-section policy
  ```

- Add `--template-format json` for JSON output.

- Use `--template-output path/to/config.toml` (or `--config` when templating) to write to a file.

You can also scaffold via `di-effect init`:

- Scaffold command:

  ```bash
  di-effect init --script scripts/run/run_policy.py --config var/config/policy.toml --config-section policy
  ```

______________________________________________________________________

## JSON Logging

Use `--log-json` to switch log output to JSON. This is useful for CI and structured log collection.
