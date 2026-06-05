# CLI Config Precedence

- **Status**: Active
- **Last Updated**: 2026-04-18
- **Reference map**: [Reference Guides Index](README.md)

Back: [Guides - Reference](README.md)

## Goals

- Provide a single, predictable precedence order for repo CLI surfaces.
- Keep config sources explicit (CLI, env, file) and auditable.

---

## Governed Entrypoint

- Canonical command-kernels:

  - `prepare_cli_args(...)`
  - `prepare_callback_args(...)`
  - `run_local_prepared_command(...)`
  - `run_prepared_command(...)`
  - `build_check_command(...)`

- Runner binding:

  - Use `run_local_prepared_command(...)` when `run()` dispatches one public same-module runner.
  - Use `run_prepared_command(...)` when dispatch stays private or resolves an imported runner.

- Required shared options: `CONFIG_OPTION`, `CONFIG_SECTION_OPTION`, `LOG_JSON_OPTION`
- Surface identity: defaults through shared runtime identity resolution. Package-owned CLIs own the
  config contract; projection wrappers are implementation residue, not authority.
- Pass explicit `script_path=...` only inside shared command kernels when overriding runtime
  identity, not in user-facing guidance.

---

## Precedence Order (Highest to Lowest)

1. CLI options (`--flag`, `--value`)
1. Environment variables (derived surface prefix, for example `DI_EFFECT_RUN_POLICY_<KEY>`)
1. Config file values (`--config` + optional `--config-section`)
1. Surface defaults

---

## Environment Prefix

The prefix is resolved from the canonical command surface:

- Surface: `policy.run`
- Implemented by:
  [`packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py`][implementation-run]
- Prefix: `DI_EFFECT_RUN_POLICY_`

Keys map to option names (uppercased). Example:

- CLI option: `--evidence-dir`
- Env var: `DI_EFFECT_RUN_POLICY_EVIDENCE_DIR`

---

## Config File Format

- Supported formats: TOML (`.toml`) and JSON (`.json`).
- The config must contain a mapping at the top level.
- `--config-section` accepts a TOML table path. JSON config files are top-level machine mappings.

Example TOML:

```toml
[policy]
evidence_dir = "var/evidence/policy"
verbose_output = true
```

Example JSON:

```json
{
  "evidence_dir": "var/evidence/policy",
  "verbose_output": true
}
```

Then invoke:

- `di-effect policy run --config config.toml --config-section policy`
- `di-effect policy run --config config.json`

---

## Inspect Resolution

Use the doctor command to inspect resolved values and sources:

- `di-effect doctor config --surface policy.run --key evidence_dir --json`
- Add `--check` to exit non-zero when defaults are used.

---

## Export Resolved Config

Use `--export` to emit resolved values as TOML/JSON for CI reproducibility:

- `di-effect doctor config --surface policy.run --export --export-output
  var/config/policy.resolved.toml`
- Add `--export-format json` for JSON output.

---

## Generate Templates

Use doctor to generate a config template (TOML by default):

- Template command:

  ```bash
  di-effect doctor config --template --surface policy.run --config-section policy
  ```

- Add `--template-format json` for JSON output.
- Use `--template-output path/to/config.toml` (or `--config` when templating) to write to a file.

You can also scaffold via `di-effect init`:

- Scaffold command:

  ```bash
  di-effect init --surface policy.run --config var/config/policy.toml --config-section policy
  ```

---

## JSON Logging

Use `--log-json` to switch log output to JSON. This is useful for CI and structured log collection.

[implementation-run]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/cli/run.py
